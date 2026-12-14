
import asyncio

from aioquic.asyncio import serve
from aioquic.asyncio.protocol import QuicConnectionProtocol
from aioquic.quic.configuration import QuicConfiguration
from aioquic.h3.connection import H3Connection
from aioquic.h3.events import HeadersReceived, DataReceived



class HTTP3Server(QuicConnectionProtocol):

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.http = H3Connection(self._quic)

        # Store request information separately for each QUIC stream
        self.requests = {}
        self.bodies = {}

    def send_response(self, stream_id, status, body):

        self.http.send_headers(
            stream_id=stream_id,
            headers=[
                (b":status", str(status).encode()),
                (b"content-type", b"text/plain")
            ]
        )

        self.http.send_data(
            stream_id=stream_id,
            data=body,
            end_stream=True
        )

        self.transmit()

    def finish_hash(self, stream_id):

        import hashlib

        body = bytes(self.bodies.pop(stream_id, b""))

        digest = hashlib.sha256(body).hexdigest()

        self.send_response(
            stream_id,
            200,
            digest.encode()
        )

        self.requests.pop(stream_id, None)

    def quic_event_received(self, event):

        for http_event in self.http.handle_event(event):

            # Process request headers
            if isinstance(http_event, HeadersReceived):

                headers = dict(http_event.headers)

                method = headers.get(b":method")
                path = headers.get(b":path")
                stream_id = http_event.stream_id

                self.requests[stream_id] = (method, path)

                # GET /
                if method == b"GET" and path == b"/":

                    self.send_response(
                        stream_id,
                        200,
                        b"HTTP/3 over QUIC is working!"
                    )

                # GET /proto
                elif method == b"GET" and path == b"/proto":

                    self.send_response(
                        stream_id,
                        200,
                        b"HTTP/3"
                    )

                # POST /hash
                elif method == b"POST" and path == b"/hash":

                    self.bodies[stream_id] = bytearray()

                    # Handle an empty request body
                    if http_event.stream_ended:
                        self.finish_hash(stream_id)

                else:
                    self.send_response(
                        stream_id,
                        404,
                        b"Not Found"
                    )

            # Process request body data
            elif isinstance(http_event, DataReceived):

                stream_id = http_event.stream_id

                if stream_id in self.bodies:
                    self.bodies[stream_id].extend(
                        http_event.data
                    )

                    # Calculate hash when the body is complete
                    if http_event.stream_ended:
                        self.finish_hash(stream_id)



async def main():

    # Configure QUIC
    configuration = QuicConfiguration(
        is_client=False,
        alpn_protocols=["h3"]
    )

    # Load server certificate
    configuration.load_cert_chain(
        "server.crt",
        "server.key"
    )

    # Start HTTP/3 server on UDP port 4433
    await serve(
        "0.0.0.0",
        4433,
        configuration=configuration,
        create_protocol=HTTP3Server
    )

    print("HTTP/3 server running on UDP port 4433...")

    # Keep server running
    await asyncio.Future()


if __name__ == "__main__":
    asyncio.run(main())

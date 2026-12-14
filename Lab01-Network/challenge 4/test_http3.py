
import asyncio
import ssl
import hashlib

from aioquic.asyncio.client import connect
from aioquic.asyncio.protocol import QuicConnectionProtocol
from aioquic.quic.configuration import QuicConfiguration
from aioquic.h3.connection import H3Connection
from aioquic.h3.events import HeadersReceived, DataReceived


class HTTP3Client(QuicConnectionProtocol):

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.http = H3Connection(self._quic)
        self.responses = {}

    async def request(self, method, path, body=b""):

        stream_id = self._quic.get_next_available_stream_id()

        future = asyncio.get_running_loop().create_future()

        self.responses[stream_id] = {
            "future": future,
            "headers": [],
            "body": bytearray()
        }

        self.http.send_headers(
            stream_id=stream_id,
            headers=[
                (b":method", method.encode()),
                (b":scheme", b"https"),
                (b":authority", b"server.netsec.lab"),
                (b":path", path.encode()),
            ],
            end_stream=(len(body) == 0)
        )

        if body:
            self.http.send_data(
                stream_id=stream_id,
                data=body,
                end_stream=True
            )

        self.transmit()

        return await future

    def quic_event_received(self, event):

        for http_event in self.http.handle_event(event):

            stream_id = http_event.stream_id

            if stream_id not in self.responses:
                continue

            response = self.responses[stream_id]

            if isinstance(http_event, HeadersReceived):
                response["headers"] = http_event.headers

                # Handle responses with no body
                if http_event.stream_ended:
                    status = next(
                        (
                            value.decode()
                            for name, value in response["headers"]
                            if name == b":status"
                        ),
                        "Unknown"
                    )

                    if not response["future"].done():
                        response["future"].set_result(
                            (status, bytes(response["body"]))
                        )

            elif isinstance(http_event, DataReceived):

                response["body"].extend(http_event.data)

                if http_event.stream_ended:

                    status = next(
                        (
                            value.decode()
                            for name, value in response["headers"]
                            if name == b":status"
                        ),
                        "Unknown"
                    )

                    result = (
                        status,
                        bytes(response["body"])
                    )

                    if not response["future"].done():
                        response["future"].set_result(result)


async def main():

    configuration = QuicConfiguration(
        is_client=True,
        alpn_protocols=["h3"]
    )

    configuration.server_name = "server.netsec.lab"

    # Disable certificate verification for this local self-signed test
    configuration.verify_mode = ssl.CERT_NONE

    async with connect(
        "127.0.0.1",
        4433,
        configuration=configuration,
        create_protocol=HTTP3Client
    ) as client:

        # =================================
        # TEST 1: GET /
        # =================================

        print("\n========== TEST GET / ==========")

        status, body = await client.request("GET", "/")

        print("Status:", status)
        print("Body:", body.decode())

        # =================================
        # TEST 2: GET /proto
        # =================================

        print("\n========== TEST GET /proto ==========")

        status, body = await client.request("GET", "/proto")

        print("Status:", status)
        print("Protocol:", body.decode())

        # =================================
        # TEST 3: CONCURRENT POST /hash
        # =================================

        print("\n========== TEST CONCURRENT /hash ==========")

        bodies = [
            b"Hello",
            b"Network Security",
            b"HTTP/3 and QUIC",
            b"A" * (256 * 1024)
        ]

        # Send all requests concurrently on the same QUIC connection
        results = await asyncio.gather(
            *[
                client.request("POST", "/hash", body)
                for body in bodies
            ]
        )

        # Check every SHA-256 result
        for i, (status, response) in enumerate(results):

            expected = hashlib.sha256(
                bodies[i]
            ).hexdigest()

            received = response.decode()

            print(f"\nRequest {i + 1}")
            print("Status:", status)
            print("Received:", received)
            print("Expected:", expected)
            print("Correct:", received == expected)


if __name__ == "__main__":
    asyncio.run(main())

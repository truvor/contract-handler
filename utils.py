import httpx


async def stream_remote_audio(url):
    async with httpx.AsyncClient() as client:
        async with client.stream("GET", url) as r:
            async for chunk in r.aiter_bytes():
                yield chunk

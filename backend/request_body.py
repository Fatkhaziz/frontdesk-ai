"""Bound request bytes before JSON parsing, including chunked requests."""
from fastapi.responses import JSONResponse

MAX_BODY_BYTES = 1024 * 1024


class BoundedRequestBody:
    def __init__(self, app):
        self.app=app

    async def __call__(self, scope, receive, send):
        if scope['type']!='http':
            return await self.app(scope,receive,send)
        headers=dict(scope.get('headers',[]))
        try:
            declared=int(headers.get(b'content-length',b'0'))
        except ValueError:
            return await JSONResponse({'detail':'Invalid request size.'},status_code=400)(scope,receive,send)
        if declared<0 or declared>MAX_BODY_BYTES:
            return await JSONResponse({'detail':'Request is too large.'},status_code=413)(scope,receive,send)
        body=bytearray()
        while True:
            message=await receive()
            if message['type']=='http.disconnect': return
            body.extend(message.get('body',b''))
            if len(body)>MAX_BODY_BYTES:
                return await JSONResponse({'detail':'Request is too large.'},status_code=413)(scope,receive,send)
            if not message.get('more_body',False): break
        replayed=False
        async def replay():
            nonlocal replayed
            if not replayed:
                replayed=True
                return {'type':'http.request','body':bytes(body),'more_body':False}
            return await receive()
        await self.app(scope,replay,send)

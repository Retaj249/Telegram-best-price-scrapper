"""Docker-only loopback display. VNC is never published by Compose."""
import asyncio
import os
import re
import secrets
import time
from pathlib import Path
from aiohttp import web, WSMsgType

tickets = {}
assets = Path('/usr/share/novnc')


def ticket():
    now = time.monotonic()
    for k in list(tickets):
        if tickets[k] <= now:
            del tickets[k]
    value = secrets.token_urlsafe(32)
    tickets[value] = now + 15
    return value


async def relay(req):
    reader, writer = await asyncio.open_connection('127.0.0.1',5900)
    ws = web.WebSocketResponse(protocols=('binary',),compress=False,heartbeat=30)

    async def receive():
        async for msg in ws:
            if msg.type != WSMsgType.BINARY:
                break
            writer.write(msg.data)
            await writer.drain()

    async def transmit():
        while chunk := await reader.read(65536):
            await ws.send_bytes(chunk)

    tasks = []
    try:
        await ws.prepare(req)
        tasks = [asyncio.create_task(receive()),asyncio.create_task(transmit())]
        await asyncio.wait(tasks,return_when=asyncio.FIRST_COMPLETED)
    finally:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks,return_exceptions=True)
        writer.close()
        await ws.close()
    return ws


async def handle(req,root,origin,headers):
    if req.path=='/health':
        if not Path('/tmp/accuup-url').exists():
            raise web.HTTPServiceUnavailable()
        try:
            os.kill(int(Path('/tmp/display.pid').read_text()),0)
        except (OSError,ValueError):
            raise web.HTTPServiceUnavailable()
        return web.Response(text='ok',headers=headers)
    if req.path=='/display':
        if req.headers.get('Origin')!=origin or tickets.pop(req.query.get('t'),0)<=time.monotonic():
            raise web.HTTPForbidden()
        return await relay(req)
    if req.path in ('/desktop','/desktop.js'):
        headers['Content-Security-Policy']+=f"; connect-src 'self' ws://{req.host}; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:"
        return web.FileResponse(root/('desktop.html' if req.path=='/desktop' else 'desktop.js'),headers=headers)
    if re.fullmatch(r'/novnc/(core|vendor)/[A-Za-z0-9_./-]+\.js',req.path):
        path=(assets/req.path.removeprefix('/novnc/')).resolve()
        if not path.is_relative_to(assets) or not path.is_file():
            raise web.HTTPNotFound()
        return web.FileResponse(path,headers=headers)

"""Telegram transport and unauthenticated reachability check."""
import asyncio
import logging
import os
import re
import secrets
from collections import defaultdict

from telethon.client.telegrambaseclient import DEFAULT_DC_ID, DEFAULT_IPV4_IP, DEFAULT_PORT
from telethon.network import MTProtoPlainSender
from telethon.network.connection import ConnectionTcpFull
from telethon.tl.functions import ReqPqMultiRequest

HOST=os.environ.get('ACCUUP_PROXY_HOST','127.0.0.1')
if not re.fullmatch('[A-Za-z0-9.-]+', HOST):
    raise ValueError('Invalid proxy hostname')

def proxy(port):
    if type(port) is not int or not 1 <= port <= 65535:
        raise ValueError('Invalid Clash port')
    return dict(proxy_type='socks5',addr=HOST,port=port,rdns=True)

async def check(port):
    try:
        await _probe(port)
    except (ConnectionError,asyncio.IncompleteReadError):
        await asyncio.sleep(.6)
        await _probe(port)

async def _probe(port):
    loggers=defaultdict(lambda:logging.getLogger('telegram.probe'))
    link=ConnectionTcpFull(DEFAULT_IPV4_IP,DEFAULT_PORT,DEFAULT_DC_ID,
                           loggers=loggers,proxy=proxy(port))
    try:
        async with asyncio.timeout(10):
            await link.connect(timeout=6)
            sender=MTProtoPlainSender(link,loggers=loggers)
            nonce=secrets.randbits(127)
            reply=await sender.send(ReqPqMultiRequest(nonce))
            if reply.nonce!=nonce:
                raise ConnectionError('Unexpected response')
    finally:
        await link.disconnect()

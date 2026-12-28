# -*- coding: utf-8 -*-
# Copyright 2023 WebEye

import httpx

class RPCClient:

    def __init__(self, name, ip, port, logger):
        self._logger = logger
        self._name = name
        self._api_url = "http://%s:%s/jsonrpc" % (ip, port)
        self._logger.debug(f'Initializing RPC client: {self._name}')
        self._client = httpx.AsyncClient(timeout=3)

    async def close(self):
        self._logger.debug(f'Closing RPC client: {self._name}')
        await self._client.aclose()

    async def ping(self, _id=1):
        p = {
            "method": "JSONRPC.Ping",
            "id": _id,
            "jsonrpc": "2.0"
        }

        try:
            self._logger.debug(f'Sending JSONRPC {p}')
            response = await self._client.post(self._api_url, json=p)
            response.raise_for_status()

            result = response.json()
            self._logger.debug(f'receiving jsonrpc {str(result)}')
            return result.get('result') == 'pong'

        except httpx.HTTPError as e:
            self._logger.debug(f'JSONRPC request failed: {e}')
            return False
        except ValueError as e:
            self._logger.debug(f'Invalid JSONRPC response: {e}')


    async def shutdown(self, _id=1):
        p = {
            "method": "System.Shutdown",
            "id": _id,
            "jsonrpc": "2.0"
        }

        try:
            self._logger.debug(f'sending JSONRPC {p}')
            response = await self._client.post(self._api_url, json=p)
            response.raise_for_status()

            result = response.json()
            self._logger.debug(f'receiving jsonrpc {str(result)}')
            if response.status_code == 200:
                if result['result'] == 'OK':
                    return True


        except httpx.HTTPError as e:
            self._logger.debug(f'JSONRPC request failed: {e}')
            return False

        except ValueError as e:
            self._logger.debug(f'Invalid JSONRPC response: {e}')

        return False
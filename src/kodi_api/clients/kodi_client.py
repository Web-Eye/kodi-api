# -*- coding: utf-8 -*-
# Copyright 2026 WebEye
import asyncio
import time

from kodi_api.clients.rpc_client import RPCClient
from kodi_api.clients.xbmc_client import XBMCClient

class KodiClient:

    def __init__(self, name = "", ip= "127.0.0.1", eventport=9777, webport=8000, keysleeptime = 30, logger=None):
        self._logger = logger
        self.name = name
        self._keysleeptime = keysleeptime

        self._logger.debug(f'Initializing Kodi client: {self.name}')

        self._xbmc_client = XBMCClient(name=name, ip=ip, port=eventport, logger=logger)
        self._rpc_client = RPCClient(name=name, ip=ip, port=webport, logger=logger)

        self.is_connected = False

        self._ping_reset_event = asyncio.Event()
        self._tasks = []

    async def stop(self):
        self._logger.debug(f'Stopping Kodi client: {self.name}')
        await self.stop_background_tasks()
        await self._rpc_client.close()
        if self.is_connected:
            self._xbmc_client.close()
            self.is_connected = False

    async def start_background_tasks(self):
        self._tasks = [
            asyncio.create_task(self._xbmc_ping_loop(), name=f'{self.name}: XBMC-Ping'),
            asyncio.create_task(self._rpc_ping_loop(), name=f'{self.name}: RCP-Ping'),
        ]

    async def stop_background_tasks(self):
        current_task = asyncio.current_task()

        tasks = [
            task for task in self._tasks
            if task is not current_task
        ]

        for task in tasks:
            self._logger.debug(f'Stopping background task "{task.get_name()}"')
            task.cancel()

        await asyncio.gather(*tasks, return_exceptions=True)

        self._tasks.clear()

    @staticmethod
    async def _sleep_at_least(seconds):
        deadline = time.perf_counter() + seconds

        while True:
            remaining = deadline - time.perf_counter()

            if remaining <= 0:
                return

            await asyncio.sleep(remaining)

    async def _xbmc_ping_loop(self):
        try:
            while True:
                try:
                    self._logger.debug('XBMC-Ping: waiting')
                    await asyncio.wait_for(
                        self._ping_reset_event.wait(),
                        timeout=55
                    )
                    self._logger.debug('XBMC-Ping: reset event received')
                    self._ping_reset_event.clear()

                except asyncio.TimeoutError:
                    self._logger.debug('XBMC-Ping: timeout, sending ping')
                    self._xbmc_client.ping()

        except asyncio.CancelledError:
            raise
        finally:
            task = asyncio.current_task()
            if task in self._tasks:
                self._tasks.remove(task)

    async def _rpc_ping_loop(self):
        while True:
            await KodiClient._sleep_at_least(120)

            self._logger.debug(f'RCP.Ping to "{self.name}"')
            if not await self._rpc_client.ping():
                self.is_connected = False
                self._logger.info(f'Disconnected from "{self.name}"')
                await self.stop_background_tasks()
                return

    async def connect(self):
        _is_connected = self.is_connected
        self.is_connected = False

        self._logger.debug(f'RCP.Ping to "{self.name}"')
        if await self._rpc_client.ping():
            self._xbmc_client.connect()
            self._ping_reset_event.set()
            self.is_connected = True

            await self.start_background_tasks()

        if self.is_connected != _is_connected:
            if self.is_connected:
                self._logger.info(f'Connected to "{self.name}"')
            else:
                self._logger.info(f'Disconnected from "{self.name}"')

        return self.is_connected

    async def ensure_connection(self):
        if not self.is_connected:
            await self.connect()

        return self.is_connected

    async def key_stroke(self, button):
        start = time.perf_counter()
        self._logger.debug(f'key_stroke begin')


        if not await self.ensure_connection():
            return 503, f'Unable to connect to Kodi server "{self.name}"'

        timemark = time.perf_counter()
        elapsed = (timemark - start) * 1000
        self._logger.debug(f'key_stroke after ensure connection: "{elapsed}"')
        start = timemark

        self._logger.debug(f'Sending keystroke: "{button}"')
        self._xbmc_client.queue_button(map='KB', button=button)
        self._ping_reset_event.set()

        timemark = time.perf_counter()
        elapsed = (timemark - start) * 1000
        self._logger.debug(f'After sending keystroke: "{elapsed}"')
        # start = timemark

        # loop = asyncio.get_running_loop()
        #
        # self._logger.debug(
        #     f'PERF: {time.perf_counter():.6f}, '
        #     f'LOOP: {loop.time():.6f}, '
        #     f'CLOCK: {time.get_clock_info("monotonic")}'
        # )
        #
        # sleep_start = time.perf_counter()
        # await KodiClient._sleep_at_least(self._keysleeptime / 1000)
        # sleep_elapsed = (time.perf_counter() - sleep_start) * 1000
        #
        # self._logger.debug(
        #     f'Sleep requested: 30ms, actual: {sleep_elapsed:.3f}ms, '
        #     f'loop: {id(asyncio.get_running_loop())}'
        # )
        #
        # loop = asyncio.get_running_loop()
        #
        # self._logger.debug(
        #     f'PERF: {time.perf_counter():.6f}, '
        #     f'LOOP: {loop.time():.6f}, '
        #     f'CLOCK: {time.get_clock_info("monotonic")}'
        # )
        #
        # timemark = time.perf_counter()
        # elapsed = (timemark - start) * 1000
        # self._logger.debug(f'Sending release_button: "{elapsed}"')
        # start = timemark
        #
        # self._xbmc_client.release_button()
        #
        # timemark = time.perf_counter()
        # elapsed = (timemark - start) * 1000
        #
        # self._logger.debug(f'key_stroke successfully called: "{elapsed}"')
        return 200, None

    async def key_press(self, button):
        if not await self.ensure_connection():
            return 503, f'Unable to connect to Kodi server "{self.name}"'

        self._xbmc_client.send_button(map='KB', button=button)
        self._ping_reset_event.set()
        return 200, None

    async def key_release(self):
        if not await self.ensure_connection():
            return 503, f'Unable to connect to Kodi server "{self.name}"'

        self._xbmc_client.release_button()
        self._ping_reset_event.set()
        return 200, None

    async def send_action(self, actionmessage):
        if not await self.ensure_connection():
            return 503, f'Unable to connect to Kodi server "{self.name}"'

        self._xbmc_client.send_action(actionmessage)
        self._ping_reset_event.set()
        return 200, None

    async def system_shutdown(self):
        if not await self.ensure_connection():
            return False

        await self._rpc_client.shutdown()
        return True


# -*- coding: utf-8 -*-
# Copyright 2026 WebEye

import asyncio
import time

from quart import Blueprint, current_app, request, jsonify
from itertools import count

from network.ssh import SSH
from network.ping import Ping
from network.wake_on_lan import WakeOnLan

request_counter = count(1)
kodi_bp = Blueprint('kodi', __name__)


def get_host(server):
    host = current_app.config['xbmc'].get(server)
    if host is None:
        current_app.logger.error(f'Server not found: {server}')
        return None, {'error': f"Unknown Kodi server: '{server}'"}, 404

    return host, None, None

def get_client(server):
    host, error_payload, error_code = get_host(server)
    if host is None:
        return None, None, error_payload, error_code

    kodi_client = host['kodi_client']
    if kodi_client is None:
        current_app.logger.error(f'Unable to get Kodi client "{server}"')
        return None, None, {'error': f'Unable to get Kodi client "{server}"'}, 500

    mapping = current_app.config['mappings'].get(host['mapping'])
    if mapping is None:
        current_app.logger.error(f'Mapping not found: {mapping}')
        return None, None, {'error': f'Mapping not found: {mapping}'}, 500

    return kodi_client, mapping, None, None

def get_response(error_code, msg):
    if error_code == 200:
        return {'status': 'Ok'}

    return {'error': msg}, error_code

def get_mapping(mapping, key, event_type):
    if not mapping:
        return None, None

    event = mapping.get(key, {})
    command = event.get(event_type) or event.get('press')

    if not command:
        return None, None

    return command.get('key'), command.get('action')

async def sleep_at_least(seconds):
    deadline = time.perf_counter() + seconds

    while True:
        remaining = deadline - time.perf_counter()

        if remaining <= 0:
            return

        await asyncio.sleep(remaining)

@kodi_bp.before_request
async def check_api_key():
    start = time.perf_counter()
    request_id = next(request_counter)
    current_app.logger.debug(f'BEFORE [{request_id}]: --------------------------------')

    expected_key = current_app.config.get('api', {}).get('API_KEY')
    provided_key = request.headers.get('X-API-Key')

    if not expected_key or provided_key != expected_key:
        return jsonify({'error': 'Unauthorized'}), 401


    elapsed = (time.perf_counter() - start) * 1000
    current_app.logger.debug(f'check_api_key.Finished: {elapsed}')

    return None

@kodi_bp.after_request
async def after_request(response):
    current_app.logger.debug(f'AFTER: --------------------------------')
    return response

@kodi_bp.route('/<server>/keyboard/sendkey', methods=['POST'])
async def send_key(server):
    start = time.perf_counter()
    current_app.logger.debug('sendkey.start')

    kodi_client, mapping, error_payload, error_code = get_client(server)

    timemark = time.perf_counter()
    current_app.logger.debug(
        f'sendkey.get_client: {(timemark - start) * 1000:.3f} ms'
    )

    if kodi_client is None or mapping is None:
        return error_payload, error_code

    start = timemark
    data = await request.get_json()

    timemark = time.perf_counter()
    current_app.logger.debug(
        f'sendkey.get_json: {(timemark - start) * 1000:.3f} ms'
    )

    start = timemark

    _type = "stroke"
    if data.get('type') is not None:
        _type = data.get('type')

    if _type == 'release':
        error_code, msg = await kodi_client.key_release()
        return get_response(error_code, msg)

    key, action = get_mapping(mapping, data.get('key'), _type)
    if key:
        if _type == 'stroke':
            error_code, msg = await kodi_client.key_stroke(key)
        elif _type == 'press':
            error_code, msg = await kodi_client.key_press(key)
        elif _type == 'release':
            error_code, msg = await kodi_client.key_release()
        elif _type == 'hold':
            error_code, msg = await kodi_client.key_press(key)
        else:
            error_code = 503
            msg = f"Unknown keyboard type: {_type}"

        timemark = time.perf_counter()
        elapsed = (timemark - start) * 1000
        if elapsed < 21:
            current_app.logger.debug(f'[POTENTIAL ERROR] sendkey.Finished: {elapsed}')
        else:
            current_app.logger.debug(f'sendkey.Finished: {elapsed}')

        return get_response(error_code, msg)
    elif action:
        error_code, msg = await kodi_client.send_action(action)
        return get_response(error_code, msg)

    error_code = 503
    msg = f"Unreasonable Payload"
    return get_response(error_code, msg)

@kodi_bp.route('/<server>/keyboard/test', methods=['GET'])
async def test(server):
    loop = asyncio.get_running_loop()

    for i in range(20):
        start_perf = time.perf_counter()
        start_loop = loop.time()

        await sleep_at_least(0.03)

        elapsed_perf = (time.perf_counter() - start_perf) * 1000
        elapsed_loop = (loop.time() - start_loop) * 1000

        current_app.logger.info(
            f'SLEEP TEST: perf={elapsed_perf:.3f} ms, '
            f'loop={elapsed_loop:.3f} ms'
        )

    return "ok", 200

@kodi_bp.route('/<server>/system/poweron', methods=['POST'])
async def power_on(server):
    host, error_payload, error_code = get_host(server)
    if host is None:
        return error_payload, error_code

    WakeOnLan.send_magic_packet(host['mac'])
    return {'status': 'ok'}

async def shutdown_host(host, kodi_client):
    if await kodi_client.system_shutdown():
        await sleep_at_least(5)
        if not await asyncio.to_thread(
                Ping.is_server_up,
                host['host']
        ):
            current_app.logger.debug(f'Successfully shutdown host {host["host"]} via Kodi')
            await kodi_client.stop()
            return

    if 'ssh' not in host:
        return

    ssh = host['ssh']

    current_app.logger.debug(f'Try to shutdown host {host["host"]} via ssh')

    await asyncio.to_thread(
        SSH.execute_sudo_command,
        host['host'],
        ssh['port'],
        ssh['username'],
        ssh['password'],
        ssh['sudo_password'],
        "sudo  -S -p '' shutdown now",
        current_app.logger,
        receive_exit_status=False
    )

@kodi_bp.route('/<server>/system/shutdown', methods=['POST'])
async def shutdown(server):
    host, error_payload, error_code = get_host(server)
    if host is None:
        return error_payload, error_code

    kodi_client = host['kodi_client']
    if kodi_client is None:
        current_app.logger.error(f'Unable to get Kodi client "{server}"')
        return {'error': f'Unable to get Kodi client "{server}"'}, 500

    asyncio.create_task(
        shutdown_host(host, kodi_client),
        name=f'shutdown-{server}'
    )

    await kodi_client.stop()
    return {'status': 'ok'}

async def reboot_host(host, kodi_client):
    if 'ssh' not in host:
        return

    ssh = host['ssh']

    await asyncio.to_thread(
        SSH.execute_sudo_command,
        host['host'],
        ssh['port'],
        ssh['username'],
        ssh['password'],
        ssh['sudo_password'],
        "sudo  -S -p '' shutdown -r now",
        current_app.logger,
        receive_exit_status=False
    )

@kodi_bp.route('/<server>/system/reboot', methods=['POST'])
async def reboot(server):
    host, error_payload, error_code = get_host(server)
    if host is None:
        return error_payload, error_code

    kodi_client = host['kodi_client']
    if kodi_client is None:
        current_app.logger.error(f'Unable to get Kodi client "{server}"')
        return {'error': f'Unable to get Kodi client "{server}"'}, 500

    asyncio.create_task(
        reboot_host(host, kodi_client),
        name=f'reboot-{server}'
    )
    return {'status': 'ok'}
# -*- coding: utf-8 -*-
# Copyright 2026 WebEye

import socket
import ipaddress

class WakeOnLan:
    @staticmethod
    def send_magic_packet(mac_address, broadcast_address = '255.255.255.255', default_port = 9):
        if mac_address:
            try:
                ip_address = broadcast_address
                port = default_port
                packet = WakeOnLan.create_magic_packet(mac_address)
                address_family = (
                    socket.AF_INET6 if WakeOnLan._is_ipv6_address(ip_address) else socket.AF_INET
                )
                with socket.socket(address_family, socket.SOCK_DGRAM) as sock:
                    sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
                    sock.connect((ip_address, port))
                    sock.send(packet)

            finally:
                pass

    @staticmethod
    def create_magic_packet(macaddress: str) -> bytes:
        if len(macaddress) == 17:
            sep = macaddress[2]
            macaddress = macaddress.replace(sep, "")
        elif len(macaddress) == 14:
            sep = macaddress[4]
            macaddress = macaddress.replace(sep, "")
        if len(macaddress) != 12:
            raise ValueError("Incorrect MAC address format")
        return bytes.fromhex("F" * 12 + macaddress * 16)

    @staticmethod
    def _is_ipv6_address(ip_address: str) -> bool:
        try:
            return isinstance(ipaddress.ip_address(ip_address), ipaddress.IPv6Address)
        except ValueError:
            return False


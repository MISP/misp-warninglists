#!/usr/bin/env python3
"""Refresh the warning list of scanner addresses published by CERT Polska."""

from ipaddress import ip_address

import requests
from bs4 import BeautifulSoup

from generator import get_version, write_to_file


SECTION = "jak-moge-powiazac-aktywnosc-w-moich-systemach-ze-skanowaniem-prowadzonym-przez-cert-polska"
SOURCE = f"https://wiedza.cert.pl/systemy-cert-polska/uslugi/artemis/#{SECTION}"
DESTINATION = "cert_pl-artemis-scanning"


def parse_addresses(html: str) -> list[str]:
    page = BeautifulSoup(html, "html.parser")
    heading = page.find(id=SECTION)
    if heading is None:
        raise ValueError("CERT Polska's Artemis scanner-address section is missing")

    address_list = heading.find_next_sibling(["ul", "h1", "h2", "h3", "h4", "h5", "h6"])
    if address_list is None or address_list.name != "ul":
        raise ValueError("CERT Polska's Artemis scanner-address list is missing")

    entries = address_list.find_all("li", recursive=False)
    if not entries:
        raise ValueError("CERT Polska's Artemis scanner-address list is empty")

    return sorted({str(ip_address(entry.get_text(strip=True))) for entry in entries})


def main():
    response = requests.get(SOURCE, timeout=30)
    response.raise_for_status()
    addresses = parse_addresses(response.text)
    warninglist = {
        "category": "known",
        "description": f"Scanner IP addresses published by CERT Polska ({SOURCE})",
        "list": addresses,
        "matching_attributes": ["ip-src", "domain|ip", "ip-src|port"],
        "name": "CERT Polska Artemis scanner IP addresses",
        "type": "cidr",
        "version": get_version(),
    }
    write_to_file(warninglist, DESTINATION)


if __name__ == "__main__":
    main()

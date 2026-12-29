#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import csv
import ipaddress

from generator import download_to_file, get_version, write_to_file, get_abspath_source_file, consolidate_networks

# These have a list of their own here, made from the operator's own data.
OWN_LIST = {'apple_private_relay', 'google_vpn', 'zscaler'}


def process(file, dst):
    l = []
    with open(get_abspath_source_file(file), 'r', encoding='utf-8') as csv_file:
        for row in csv.DictReader(csv_file):
            if row['confidence'] != 'high' or row['provider'] in OWN_LIST:
                continue
            start = ipaddress.ip_address(row['start_ip'])
            end = ipaddress.ip_address(row['end_ip'])
            l.extend(ipaddress.summarize_address_range(start, end))

    warninglist = {
        'name': 'List of known privacy relay and secure web gateway IP address ranges',
        'version': get_version(),
        'category': 'known',
        'description': "Egress IP address ranges of Cloudflare WARP and of company web gateways such as Cisco's, from https://github.com/internetdata/relay-ip-database (CC BY-SA 4.0)",
        'type': 'cidr',
        'list': consolidate_networks(l),
        'matching_attributes': ["ip-src", "ip-dst", "domain|ip", "ip-src|port", "ip-dst|port"]
    }

    write_to_file(warninglist, dst)


if __name__ == '__main__':
    relay_url = "https://github.com/internetdata/relay-ip-database/releases/latest/download/relay_ip_v1.csv.gz"
    relay_file = "internetdata_relay_ip.csv"
    relay_dst = "internetdata-relay"

    download_to_file(relay_url, relay_file, gzip_enable=True)
    process(relay_file, relay_dst)

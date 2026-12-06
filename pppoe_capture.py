#!/usr/bin/env python3
# PPPoE credential capture. Use only on your own line/subscription.
# Acts as a temporary PPPoE access concentrator and reads the PAP credentials.

import os
import sys
import time
import datetime

try:
    from scapy.all import (
        conf, sniff, sendp, get_if_hwaddr,
        Ether, Dot1Q, Padding,
        PPPoED, PPPoED_Tags, PPPoETag, PPPoE, PPP,
        PPP_LCP_Configure, PPP_LCP_Auth_Protocol_Option, PPP_PAP_Request,
    )
except ImportError:
    print("scapy not installed. Run:  python -m pip install scapy rich")
    input("Press Enter to exit...")
    sys.exit(1)

OUT_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "credentials.txt")
LISTEN_SECONDS = 180
AC_NAME = "capture-ac"

PADI, PADO, PADR, PADS = 0x09, 0x07, 0x19, 0x65
T_SERVICE, T_AC_NAME, T_HOST_UNIQ, T_AC_COOKIE = 0x0101, 0x0102, 0x0103, 0x0104


class PPPoECapture:
    def __init__(self, iface):
        self.iface = iface
        self.src_mac = get_if_hwaddr(iface)
        self.session_id = int.from_bytes(os.urandom(2), "big") or 0x1234
        self.host_uniq = b""
        self.username = None
        self.password = None
        self.peer_mac = None

    @staticmethod
    def _vlan(pkt):
        return pkt[Dot1Q].vlan if pkt.haslayer(Dot1Q) else None

    def _l2(self, dst, vlan):
        base = Ether(src=self.src_mac, dst=dst)
        return base / Dot1Q(vlan=vlan) if vlan is not None else base

    def _send(self, pkt):
        sendp(pkt / Padding(load=b"\x00" * 24), iface=self.iface, verbose=False)

    @staticmethod
    def _tag(pkt, tag_type):
        if pkt.haslayer(PPPoED_Tags):
            for t in pkt[PPPoED_Tags].tag_list:
                if t.tag_type == tag_type:
                    return t.tag_value
        return None

    def _reply_padi(self, pkt):
        vlan = self._vlan(pkt)
        hu = self._tag(pkt, T_HOST_UNIQ)
        self.host_uniq = hu if hu is not None else os.urandom(8)
        self._send(
            self._l2(pkt[Ether].src, vlan) / PPPoED(code=PADO)
            / PPPoED_Tags(tag_list=[
                PPPoETag(tag_type=T_SERVICE, tag_value=""),
                PPPoETag(tag_type=T_AC_NAME, tag_value=AC_NAME),
                PPPoETag(tag_type=T_HOST_UNIQ, tag_value=self.host_uniq),
                PPPoETag(tag_type=T_AC_COOKIE, tag_value=os.urandom(16)),
            ])
        )

    def _reply_padr(self, pkt):
        vlan = self._vlan(pkt)
        cookie = self._tag(pkt, T_AC_COOKIE) or b""
        self._send(
            self._l2(pkt[Ether].src, vlan) / PPPoED(code=PADS, sessionid=self.session_id)
            / PPPoED_Tags(tag_list=[
                PPPoETag(tag_type=T_SERVICE, tag_value=""),
                PPPoETag(tag_type=T_HOST_UNIQ, tag_value=self.host_uniq),
                PPPoETag(tag_type=T_AC_COOKIE, tag_value=cookie),
            ])
        )

    def _lcp(self, pkt):
        vlan = self._vlan(pkt)
        sid = pkt[PPPoE].sessionid
        l2 = self._l2(pkt[Ether].src, vlan)
        self._send(l2 / PPPoE(sessionid=sid) / PPP()
                   / PPP_LCP_Configure(code=2, id=pkt[PPP_LCP_Configure].id,
                                       options=pkt[PPP_LCP_Configure].options))
        self._send(l2 / PPPoE(sessionid=sid) / PPP()
                   / PPP_LCP_Configure(code=1, id=0x42,
                                       options=[PPP_LCP_Auth_Protocol_Option()]))

    def handle(self, pkt):
        if pkt.haslayer(PPPoED):
            code = pkt[PPPoED].code
            if code == PADI:
                self._reply_padi(pkt)
            elif code == PADR:
                self._reply_padr(pkt)
        elif pkt.haslayer(PPP_PAP_Request):
            self.username = pkt[PPP_PAP_Request].username.decode(errors="replace")
            self.password = pkt[PPP_PAP_Request].password.decode(errors="replace")
            self.peer_mac = pkt[Ether].src
        elif pkt.haslayer(PPP_LCP_Configure) and pkt[PPP_LCP_Configure].code == 1:
            self._lcp(pkt)

    def done(self, pkt):
        return pkt.haslayer(PPP_PAP_Request)


def pick_iface():
    skip = ("loopback", "bluetooth", "wan miniport", "wi-fi", "wireless",
            "wifi", "virtual", "vmware", "hyper-v", "vethernet", "tap", "npcap")
    everything, wired = [], []
    for i in conf.ifaces.values():
        name = getattr(i, "name", "") or ""
        desc = getattr(i, "description", "") or ""
        mac = getattr(i, "mac", "") or ""
        if not mac:
            continue
        everything.append((name, desc, mac))
        if not any(k in (name + " " + desc).lower() for k in skip):
            wired.append((name, desc, mac))
    items = wired or everything
    if not items:
        return None
    if len(items) == 1:
        print(f"Interface: {items[0][0]}  ({items[0][1]})")
        return items[0][0]
    print("Select the wired (Ethernet) interface:\n")
    for i, (n, d, m) in enumerate(items, 1):
        print(f"  [{i}] {n}  |  {d}  |  {m}")
    while True:
        s = input("\nNumber: ").strip()
        if s.isdigit() and 1 <= int(s) <= len(items):
            return items[int(s) - 1][0]
        print("Invalid.")


def write_result(c):
    with open(OUT_FILE, "w", encoding="utf-8") as f:
        f.write("PPPoE credentials\n")
        f.write("Date: %s\n" % datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        f.write("=" * 40 + "\n\n")
        if c.username and c.password:
            f.write("STATUS: OK\n\n")
            f.write("Username : %s\n" % c.username)
            f.write("Password : %s\n" % c.password)
            f.write("Peer MAC : %s\n" % c.peer_mac)
        else:
            f.write("STATUS: FAILED - no credentials captured.\n\n")
            f.write("- Is the modem WAN cable plugged into this PC?\n")
            f.write("- Power-cycle the modem to trigger a fresh PPPoE attempt, then retry.\n")
            f.write("- If fiber goes straight into the modem (no external ONT), this won't work.\n")


def main():
    print("PPPoE credential capture  (use only on your own line)\n")
    iface = pick_iface()
    if not iface:
        print("No interface found. Is Npcap installed?")
        input("Press Enter to exit...")
        return

    print(f"\nListening on {iface} for up to {LISTEN_SECONDS}s...")
    print("Modem WAN cable must be connected to this PC. Waiting...\n")

    c = PPPoECapture(iface)
    t0 = time.time()
    try:
        sniff(iface=iface, prn=c.handle,
              lfilter=lambda p: p.haslayer(PPPoED) or p.haslayer(PPP),
              stop_filter=c.done, store=0, timeout=LISTEN_SECONDS)
    except Exception as e:
        print(f"Error: {e}")
        input("Press Enter to exit...")
        return

    write_result(c)
    dt = int(time.time() - t0)
    if c.username and c.password:
        print(f"\nOK ({dt}s). Saved to credentials.txt")
    else:
        print(f"\nFailed ({dt}s). See README troubleshooting.")
    print(f"File: {OUT_FILE}")
    input("\nPress Enter to exit...")


if __name__ == "__main__":
    main()

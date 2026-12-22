# NEXUS Isolated Lab Baseline — MikroTik CHR (RouterOS v7)
# SCOPE: Private isolated lab subnet ONLY (10.10.20.0/24). Do NOT expose lab services to public networks.
# Verify interface names (/interface print) before importing.

/system identity set name=NEXUS-CHR-LAB
/ip address add address=10.10.20.1/24 interface=ether2 comment="NEXUS-Lab-LAN"
/ip dhcp-client add interface=ether1 disabled=no comment="VMware-NAT-WAN"
/ip dns set allow-remote-requests=no
/ip firewall filter add chain=input connection-state=established,related action=accept comment="Allow established"
/ip firewall filter add chain=input in-interface=ether2 src-address=10.10.20.0/24 action=accept comment="Allow lab subnet"
/ip firewall filter add chain=input in-interface=ether1 action=drop comment="Drop unsolicited WAN input"
/ip firewall nat add chain=srcnat out-interface=ether1 src-address=10.10.20.0/24 action=masquerade comment="Optional lab NAT"

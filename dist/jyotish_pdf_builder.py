#!/usr/bin/env python3
"""
Jyotish Horoscope Skill — Universal PDF Report Generator (Python 3)
Uses WeasyPrint when available, falls back to ReportLab (with Cyrillic TTF detection),
and always writes a print-ready HTML file alongside the PDF.

Usage:
  python scripts/generate_pdf.py <chart.json> <content.json> <brand.json> <output.pdf> [--html <output.html>]
"""

import argparse
import base64
import html as html_lib
import json
import os
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent

# Optional embedded fallbacks injected by scripts/build_dist.mjs for standalone distribution
EMBEDDED_CSS_B64 = "LyogPT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT0KICAgSnlvdGlzaCBIb3Jvc2NvcGUgU2tpbGwg4oCUIEVkaXRvcmlhbCBQREYgUHJpbnQgU3R5bGVzaGVldCAoQTQsIEN5cmlsbGljLXNhZmUpCiAgID09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09ICovCgo6cm9vdCwKW2RhdGEtdGhlbWU9Iml2b3J5X2dvbGQiXSB7CiAgLS1iZy1wYWdlOiAjZmZmZmZmOwogIC0tYmctY292ZXI6ICNmYWY3ZjI7CiAgLS1iZy1jYXJkOiAjZmNmYWY2OwogIC0tYmctdGludDogI2YzZWNlMDsKICAtLWJnLWNhbGxvdXQtYWR2aWNlOiAjZjRmN2YyOwogIC0tYm9yZGVyLWNhbGxvdXQtYWR2aWNlOiAjNWU3YTU2OwogIC0tYmctY2FsbG91dC13YXJuOiAjZmRmNmVlOwogIC0tYm9yZGVyLWNhbGxvdXQtd2FybjogI2I1NmYyYTsKICAtLXRleHQtbWFpbjogIzFmMjQyYjsKICAtLXRleHQtbXV0ZWQ6ICM1YjYyNmQ7CiAgLS1hY2NlbnQ6ICM5YTcyMjg7CiAgLS1hY2NlbnQtc3Ryb25nOiAjNmU0ZTE0OwogIC0tYm9yZGVyOiAjZGZkNGMzOwogIC0tY2hhcnQtc3Ryb2tlOiAjOGM2NzI0OwogIC0tY2hhcnQtZmlsbDogI2ZkZmFmNTsKICAtLWJhZGdlLWJnOiAjZWZlNmQ1Owp9CgpbZGF0YS10aGVtZT0ibWlkbmlnaHRfY29zbW9zIl0gewogIC0tYmctcGFnZTogI2ZmZmZmZjsKICAtLWJnLWNvdmVyOiAjMTUxYzMwOwogIC0tYmctY2FyZDogI2Y3ZjlmYzsKICAtLWJnLXRpbnQ6ICNlZGYxZjg7CiAgLS1iZy1jYWxsb3V0LWFkdmljZTogI2VmZjVmYjsKICAtLWJvcmRlci1jYWxsb3V0LWFkdmljZTogIzNiNWI5ZDsKICAtLWJnLWNhbGxvdXQtd2FybjogI2ZkZjRlZjsKICAtLWJvcmRlci1jYWxsb3V0LXdhcm46ICNiODVjMzg7CiAgLS10ZXh0LW1haW46ICMxODIwMzI7CiAgLS10ZXh0LW11dGVkOiAjNTI1ZDczOwogIC0tYWNjZW50OiAjMmM0YTg3OwogIC0tYWNjZW50LXN0cm9uZzogIzE5MmI1MjsKICAtLWJvcmRlcjogI2NmZDhlODsKICAtLWNoYXJ0LXN0cm9rZTogIzJjNGE4NzsKICAtLWNoYXJ0LWZpbGw6ICNmOWZiZmY7CiAgLS1iYWRnZS1iZzogI2UzZWFmNjsKfQoKW2RhdGEtdGhlbWU9Im1pbmltYWxfc2FuZCJdIHsKICAtLWJnLXBhZ2U6ICNmZmZmZmY7CiAgLS1iZy1jb3ZlcjogI2Y4ZjRlZjsKICAtLWJnLWNhcmQ6ICNmY2ZhZjc7CiAgLS1iZy10aW50OiAjZjJlYmUzOwogIC0tYmctY2FsbG91dC1hZHZpY2U6ICNmNGY2ZjM7CiAgLS1ib3JkZXItY2FsbG91dC1hZHZpY2U6ICM1YjcyNWU7CiAgLS1iZy1jYWxsb3V0LXdhcm46ICNmYmYyZWU7CiAgLS1ib3JkZXItY2FsbG91dC13YXJuOiAjYTg1ZDNiOwogIC0tdGV4dC1tYWluOiAjMjIyMjIyOwogIC0tdGV4dC1tdXRlZDogIzY2NjE1YjsKICAtLWFjY2VudDogI2E4NWQzYjsKICAtLWFjY2VudC1zdHJvbmc6ICM3ODNkMjM7CiAgLS1ib3JkZXI6ICNlMmQ4Y2Q7CiAgLS1jaGFydC1zdHJva2U6ICM5NjUyMzM7CiAgLS1jaGFydC1maWxsOiAjZmRmYmY4OwogIC0tYmFkZ2UtYmc6ICNlZmU0ZGE7Cn0KCkBwYWdlIHsKICBzaXplOiBBNDsKICBtYXJnaW46IDE4bW0gMTZtbSAxOG1tIDE2bW07CiAgQGJvdHRvbS1sZWZ0IHsKICAgIGNvbnRlbnQ6IGF0dHIoZGF0YS1mb290ZXIpOwogICAgZm9udC1mYW1pbHk6ICJTZWdvZSBVSSIsICJEZWphVnUgU2FucyIsIEFyaWFsLCBzYW5zLXNlcmlmOwogICAgZm9udC1zaXplOiA4cHQ7CiAgICBjb2xvcjogIzc3Nzc3NzsKICB9CiAgQGJvdHRvbS1yaWdodCB7CiAgICBjb250ZW50OiAi0KHRgtGALiAiIGNvdW50ZXIocGFnZSk7CiAgICBmb250LWZhbWlseTogIlNlZ29lIFVJIiwgIkRlamFWdSBTYW5zIiwgQXJpYWwsIHNhbnMtc2VyaWY7CiAgICBmb250LXNpemU6IDhwdDsKICAgIGNvbG9yOiAjNzc3Nzc3OwogIH0KfQoKQHBhZ2UgOmZpcnN0IHsKICBtYXJnaW46IDA7CiAgQGJvdHRvbS1sZWZ0IHsgY29udGVudDogbm9uZTsgfQogIEBib3R0b20tcmlnaHQgeyBjb250ZW50OiBub25lOyB9Cn0KCiogewogIGJveC1zaXppbmc6IGJvcmRlci1ib3g7Cn0KCmh0bWwsCmJvZHkgewogIG1hcmdpbjogMDsKICBwYWRkaW5nOiAwOwogIGJhY2tncm91bmQ6IHZhcigtLWJnLXBhZ2UpOwogIGNvbG9yOiB2YXIoLS10ZXh0LW1haW4pOwogIGZvbnQtZmFtaWx5OiAiU2Vnb2UgVUkiLCAiSW50ZXIiLCAiRGVqYVZ1IFNhbnMiLCBBcmlhbCwgc2Fucy1zZXJpZjsKICBmb250LXNpemU6IDEwcHQ7CiAgbGluZS1oZWlnaHQ6IDEuNTQ7CiAgLXdlYmtpdC1wcmludC1jb2xvci1hZGp1c3Q6IGV4YWN0OwogIHByaW50LWNvbG9yLWFkanVzdDogZXhhY3Q7Cn0KCmgxLCBoMiwgaDMsIC5zZXJpZiB7CiAgZm9udC1mYW1pbHk6IEdlb3JnaWEsICJQVCBTZXJpZiIsICJEZWphVnUgU2VyaWYiLCAiVGltZXMgTmV3IFJvbWFuIiwgc2VyaWY7CiAgY29sb3I6IHZhcigtLXRleHQtbWFpbik7CiAgbWFyZ2luLXRvcDogMDsKfQoKLyogQ292ZXIgUGFnZSAqLwouY292ZXItcGFnZSB7CiAgbWluLWhlaWdodDogMjk2bW07CiAgcGFkZGluZzogMjhtbSAyMm1tIDIybW0gMjJtbTsKICBiYWNrZ3JvdW5kOiB2YXIoLS1iZy1jb3Zlcik7CiAgZGlzcGxheTogZmxleDsKICBmbGV4LWRpcmVjdGlvbjogY29sdW1uOwogIGp1c3RpZnktY29udGVudDogc3BhY2UtYmV0d2VlbjsKICBwYWdlLWJyZWFrLWFmdGVyOiBhbHdheXM7CiAgYnJlYWstYWZ0ZXI6IHBhZ2U7CiAgYm9yZGVyLWJvdHRvbTogNHB4IHNvbGlkIHZhcigtLWFjY2VudCk7Cn0KCltkYXRhLXRoZW1lPSJtaWRuaWdodF9jb3Ntb3MiXSAuY292ZXItcGFnZSwKW2RhdGEtdGhlbWU9Im1pZG5pZ2h0X2Nvc21vcyJdIC5jb3Zlci1wYWdlIGgxLApbZGF0YS10aGVtZT0ibWlkbmlnaHRfY29zbW9zIl0gLmNvdmVyLXBhZ2UgLmNvdmVyLXN1YnRpdGxlLApbZGF0YS10aGVtZT0ibWlkbmlnaHRfY29zbW9zIl0gLmNvdmVyLXBhZ2UgLmNvdmVyLW1ldGEtdmFsdWUgewogIGNvbG9yOiAjZjdmOGZjOwp9CgpbZGF0YS10aGVtZT0ibWlkbmlnaHRfY29zbW9zIl0gLmNvdmVyLXBhZ2UgLmNvdmVyLWJyYW5kLApbZGF0YS10aGVtZT0ibWlkbmlnaHRfY29zbW9zIl0gLmNvdmVyLXBhZ2UgLmNvdmVyLW1ldGEtbGFiZWwsCltkYXRhLXRoZW1lPSJtaWRuaWdodF9jb3Ntb3MiXSAuY292ZXItcGFnZSAuY292ZXItdGFnbGluZSB7CiAgY29sb3I6ICNiOGM2ZTM7Cn0KCltkYXRhLXRoZW1lPSJtaWRuaWdodF9jb3Ntb3MiXSAuY292ZXItcGFnZSAuY292ZXItY2FyZCB7CiAgYmFja2dyb3VuZDogcmdiYSgyNTUsIDI1NSwgMjU1LCAwLjA4KTsKICBib3JkZXItY29sb3I6IHJnYmEoMjU1LCAyNTUsIDI1NSwgMC4yKTsKfQoKLmNvdmVyLWJyYW5kIHsKICBmb250LXNpemU6IDEwcHQ7CiAgbGV0dGVyLXNwYWNpbmc6IDAuMTRlbTsKICB0ZXh0LXRyYW5zZm9ybTogdXBwZXJjYXNlOwogIGNvbG9yOiB2YXIoLS1hY2NlbnQtc3Ryb25nKTsKICBmb250LXdlaWdodDogNzAwOwp9CgouY292ZXItdGFnbGluZSB7CiAgZm9udC1zaXplOiA5LjVwdDsKICBjb2xvcjogdmFyKC0tdGV4dC1tdXRlZCk7CiAgbWFyZ2luLXRvcDogNHB4Owp9CgouY292ZXItaGVybyB7CiAgbWFyZ2luOiAyNG1tIDAgMTRtbSAwOwp9CgouY292ZXIta2lja2VyIHsKICBkaXNwbGF5OiBpbmxpbmUtYmxvY2s7CiAgcGFkZGluZzogNHB4IDEycHg7CiAgYm9yZGVyLXJhZGl1czogOTk5cHg7CiAgYmFja2dyb3VuZDogdmFyKC0tYmFkZ2UtYmcpOwogIGNvbG9yOiB2YXIoLS1hY2NlbnQtc3Ryb25nKTsKICBmb250LXNpemU6IDguNXB0OwogIGZvbnQtd2VpZ2h0OiA2MDA7CiAgbGV0dGVyLXNwYWNpbmc6IDAuMDZlbTsKICB0ZXh0LXRyYW5zZm9ybTogdXBwZXJjYXNlOwogIG1hcmdpbi1ib3R0b206IDE0cHg7Cn0KCi5jb3Zlci10aXRsZSB7CiAgZm9udC1zaXplOiAyOHB0OwogIGxpbmUtaGVpZ2h0OiAxLjE4OwogIG1hcmdpbi1ib3R0b206IDEwcHg7Cn0KCi5jb3Zlci1jbGllbnQtbmFtZSB7CiAgZm9udC1zaXplOiAyMHB0OwogIGNvbG9yOiB2YXIoLS1hY2NlbnQpOwogIGZvbnQtZmFtaWx5OiBHZW9yZ2lhLCAiUFQgU2VyaWYiLCAiVGltZXMgTmV3IFJvbWFuIiwgc2VyaWY7CiAgbWFyZ2luLWJvdHRvbTogMTRweDsKfQoKLmNvdmVyLXN1YnRpdGxlIHsKICBmb250LXNpemU6IDExLjVwdDsKICBjb2xvcjogdmFyKC0tdGV4dC1tdXRlZCk7CiAgbWF4LXdpZHRoOiAxNDBtbTsKfQoKLmNvdmVyLWNhcmQgewogIGJhY2tncm91bmQ6IHZhcigtLWJnLXBhZ2UpOwogIGJvcmRlcjogMXB4IHNvbGlkIHZhcigtLWJvcmRlcik7CiAgYm9yZGVyLXJhZGl1czogMTBweDsKICBwYWRkaW5nOiAxNnB4IDIwcHg7Cn0KCi5jb3Zlci1tZXRhLWdyaWQgewogIGRpc3BsYXk6IGdyaWQ7CiAgZ3JpZC10ZW1wbGF0ZS1jb2x1bW5zOiByZXBlYXQoMiwgMWZyKTsKICBnYXA6IDEycHggMjBweDsKfQoKLmNvdmVyLW1ldGEtbGFiZWwgewogIGZvbnQtc2l6ZTogOHB0OwogIHRleHQtdHJhbnNmb3JtOiB1cHBlcmNhc2U7CiAgbGV0dGVyLXNwYWNpbmc6IDAuMDZlbTsKICBjb2xvcjogdmFyKC0tdGV4dC1tdXRlZCk7Cn0KCi5jb3Zlci1tZXRhLXZhbHVlIHsKICBmb250LXNpemU6IDEwLjVwdDsKICBmb250LXdlaWdodDogNjAwOwogIG1hcmdpbi10b3A6IDJweDsKfQoKLmNvdmVyLWZvb3RlciB7CiAgZm9udC1zaXplOiA4LjVwdDsKICBjb2xvcjogdmFyKC0tdGV4dC1tdXRlZCk7CiAgZGlzcGxheTogZmxleDsKICBqdXN0aWZ5LWNvbnRlbnQ6IHNwYWNlLWJldHdlZW47CiAgYm9yZGVyLXRvcDogMXB4IHNvbGlkIHZhcigtLWJvcmRlcik7CiAgcGFkZGluZy10b3A6IDEwcHg7Cn0KCi8qIE1haW4gQ29udGVudCAqLwouY29udGVudC13cmFwIHsKICBwYWRkaW5nOiAwOwp9CgouYWNjdXJhY3ktYmFubmVyIHsKICBiYWNrZ3JvdW5kOiB2YXIoLS1iZy10aW50KTsKICBib3JkZXItbGVmdDogNHB4IHNvbGlkIHZhcigtLWFjY2VudCk7CiAgcGFkZGluZzogMTBweCAxNHB4OwogIGJvcmRlci1yYWRpdXM6IDAgNnB4IDZweCAwOwogIGZvbnQtc2l6ZTogOS4ycHQ7CiAgbWFyZ2luLWJvdHRvbTogMTZweDsKfQoKLyogUXVpY2sgU3VtbWFyeSAqLwouc3VtbWFyeS1ib3ggewogIGJhY2tncm91bmQ6IHZhcigtLWJnLWNhcmQpOwogIGJvcmRlcjogMXB4IHNvbGlkIHZhcigtLWJvcmRlcik7CiAgYm9yZGVyLXJhZGl1czogMTBweDsKICBwYWRkaW5nOiAxNnB4IDE4cHg7CiAgbWFyZ2luLWJvdHRvbTogMThweDsKICBicmVhay1pbnNpZGU6IGF2b2lkOwp9Cgouc2VjdGlvbi1leWVicm93IHsKICBmb250LXNpemU6IDhwdDsKICB0ZXh0LXRyYW5zZm9ybTogdXBwZXJjYXNlOwogIGxldHRlci1zcGFjaW5nOiAwLjEyZW07CiAgY29sb3I6IHZhcigtLWFjY2VudC1zdHJvbmcpOwogIGZvbnQtd2VpZ2h0OiA3MDA7CiAgbWFyZ2luLWJvdHRvbTogNHB4Owp9Cgouc3VtbWFyeS1oZWFkbGluZSB7CiAgZm9udC1zaXplOiAxNXB0OwogIG1hcmdpbi1ib3R0b206IDEycHg7Cn0KCi5zdW1tYXJ5LWNhcmRzIHsKICBkaXNwbGF5OiBncmlkOwogIGdyaWQtdGVtcGxhdGUtY29sdW1uczogcmVwZWF0KDMsIDFmcik7CiAgZ2FwOiAxMHB4OwogIG1hcmdpbi1ib3R0b206IDEycHg7Cn0KCi5taW5pLWNhcmQgewogIGJhY2tncm91bmQ6IHZhcigtLWJnLXBhZ2UpOwogIGJvcmRlcjogMXB4IHNvbGlkIHZhcigtLWJvcmRlcik7CiAgYm9yZGVyLXJhZGl1czogOHB4OwogIHBhZGRpbmc6IDEwcHggMTJweDsKfQoKLm1pbmktY2FyZC10aXRsZSB7CiAgZm9udC1zaXplOiA4LjJwdDsKICBmb250LXdlaWdodDogNzAwOwogIHRleHQtdHJhbnNmb3JtOiB1cHBlcmNhc2U7CiAgY29sb3I6IHZhcigtLWFjY2VudC1zdHJvbmcpOwogIG1hcmdpbi1ib3R0b206IDRweDsKfQoKLm1pbmktY2FyZCBwIHsKICBtYXJnaW46IDA7CiAgZm9udC1zaXplOiA5cHQ7CiAgbGluZS1oZWlnaHQ6IDEuNDI7Cn0KCi5idWxsZXQtbGlzdCB7CiAgbWFyZ2luOiA4cHggMCAwIDA7CiAgcGFkZGluZy1sZWZ0OiAxOHB4Owp9CgouYnVsbGV0LWxpc3QgbGkgewogIG1hcmdpbi1ib3R0b206IDVweDsKfQoKLyogUGFzc3BvcnQ6IFNWRyBDaGFydHMgJiBUYWJsZXMgKi8KLmNoYXJ0cy1zZWN0aW9uIHsKICBtYXJnaW4tYm90dG9tOiAyMHB4OwogIHBhZ2UtYnJlYWstYWZ0ZXI6IGFsd2F5czsKICBicmVhay1hZnRlcjogcGFnZTsKfQoKLmNoYXJ0cy1ncmlkIHsKICBkaXNwbGF5OiBncmlkOwogIGdyaWQtdGVtcGxhdGUtY29sdW1uczogcmVwZWF0KDIsIDFmcik7CiAgZ2FwOiAxNHB4OwogIG1hcmdpbi1ib3R0b206IDE2cHg7CiAgYnJlYWstaW5zaWRlOiBhdm9pZDsKfQoKLmNoYXJ0LWJveCB7CiAgYm9yZGVyOiAxcHggc29saWQgdmFyKC0tYm9yZGVyKTsKICBib3JkZXItcmFkaXVzOiAxMHB4OwogIHBhZGRpbmc6IDEwcHggMTJweCAxMnB4IDEycHg7CiAgYmFja2dyb3VuZDogdmFyKC0tYmctY2FyZCk7CiAgdGV4dC1hbGlnbjogY2VudGVyOwogIGJyZWFrLWluc2lkZTogYXZvaWQ7Cn0KCi5jaGFydC1ib3gtdGl0bGUgewogIGZvbnQtc2l6ZTogMTAuNXB0OwogIGZvbnQtd2VpZ2h0OiA3MDA7CiAgbWFyZ2luLWJvdHRvbTogMnB4Owp9CgouY2hhcnQtYm94LXN1YnRpdGxlIHsKICBmb250LXNpemU6IDguM3B0OwogIGNvbG9yOiB2YXIoLS10ZXh0LW11dGVkKTsKICBtYXJnaW4tYm90dG9tOiA4cHg7Cn0KCi5jaGFydC1zdmcgewogIHdpZHRoOiAxMDAlOwogIG1heC13aWR0aDogMjY1cHg7CiAgaGVpZ2h0OiBhdXRvOwogIGRpc3BsYXk6IGJsb2NrOwogIG1hcmdpbjogMCBhdXRvOwp9CgoucGFuY2hhbmdhLWJhciB7CiAgZGlzcGxheTogZ3JpZDsKICBncmlkLXRlbXBsYXRlLWNvbHVtbnM6IHJlcGVhdCg1LCAxZnIpOwogIGdhcDogOHB4OwogIG1hcmdpbi1ib3R0b206IDE0cHg7CiAgYnJlYWstaW5zaWRlOiBhdm9pZDsKfQoKLnBhbmNoYW5nYS1jZWxsIHsKICBiYWNrZ3JvdW5kOiB2YXIoLS1iZy1jYXJkKTsKICBib3JkZXI6IDFweCBzb2xpZCB2YXIoLS1ib3JkZXIpOwogIGJvcmRlci1yYWRpdXM6IDZweDsKICBwYWRkaW5nOiA3cHggOXB4Owp9CgoucGFuY2hhbmdhLWxhYmVsIHsKICBmb250LXNpemU6IDcuNXB0OwogIHRleHQtdHJhbnNmb3JtOiB1cHBlcmNhc2U7CiAgY29sb3I6IHZhcigtLXRleHQtbXV0ZWQpOwp9CgoucGFuY2hhbmdhLXZhbCB7CiAgZm9udC1zaXplOiA5cHQ7CiAgZm9udC13ZWlnaHQ6IDYwMDsKICBtYXJnaW4tdG9wOiAycHg7Cn0KCi8qIFRhYmxlcyAqLwp0YWJsZS5kYXRhLXRhYmxlIHsKICB3aWR0aDogMTAwJTsKICBib3JkZXItY29sbGFwc2U6IGNvbGxhcHNlOwogIGZvbnQtc2l6ZTogOC43cHQ7CiAgbWFyZ2luLWJvdHRvbTogMTRweDsKICBicmVhay1pbnNpZGU6IGF2b2lkOwp9Cgp0YWJsZS5kYXRhLXRhYmxlIHRoIHsKICBiYWNrZ3JvdW5kOiB2YXIoLS1iZy10aW50KTsKICBjb2xvcjogdmFyKC0tdGV4dC1tYWluKTsKICB0ZXh0LWFsaWduOiBsZWZ0OwogIGZvbnQtd2VpZ2h0OiA3MDA7CiAgcGFkZGluZzogNnB4IDhweDsKICBib3JkZXItYm90dG9tOiAycHggc29saWQgdmFyKC0tYWNjZW50KTsKfQoKdGFibGUuZGF0YS10YWJsZSB0ZCB7CiAgcGFkZGluZzogNS41cHggOHB4OwogIGJvcmRlci1ib3R0b206IDFweCBzb2xpZCB2YXIoLS1ib3JkZXIpOwogIHZlcnRpY2FsLWFsaWduOiB0b3A7Cn0KCnRhYmxlLmRhdGEtdGFibGUgdHI6bnRoLWNoaWxkKGV2ZW4pIHRkIHsKICBiYWNrZ3JvdW5kOiAjZmFmYWZhOwp9CgoudGFnIHsKICBkaXNwbGF5OiBpbmxpbmUtYmxvY2s7CiAgcGFkZGluZzogMXB4IDZweDsKICBib3JkZXItcmFkaXVzOiA0cHg7CiAgZm9udC1zaXplOiA3LjVwdDsKICBmb250LXdlaWdodDogNjAwOwogIGJhY2tncm91bmQ6IHZhcigtLWJhZGdlLWJnKTsKICBjb2xvcjogdmFyKC0tYWNjZW50LXN0cm9uZyk7Cn0KCi8qIENoYXB0ZXJzICovCi5jaGFwdGVyIHsKICBtYXJnaW4tYm90dG9tOiAyMHB4Owp9CgouY2hhcHRlci1oZWFkZXIgewogIGJvcmRlci1ib3R0b206IDJweCBzb2xpZCB2YXIoLS1hY2NlbnQpOwogIHBhZGRpbmctYm90dG9tOiA2cHg7CiAgbWFyZ2luLWJvdHRvbTogMTJweDsKICBicmVhay1hZnRlcjogYXZvaWQ7Cn0KCi5jaGFwdGVyLW51bSB7CiAgZm9udC1zaXplOiA4LjVwdDsKICB0ZXh0LXRyYW5zZm9ybTogdXBwZXJjYXNlOwogIGxldHRlci1zcGFjaW5nOiAwLjE0ZW07CiAgY29sb3I6IHZhcigtLWFjY2VudCk7CiAgZm9udC13ZWlnaHQ6IDcwMDsKfQoKLmNoYXB0ZXItdGl0bGUgewogIGZvbnQtc2l6ZTogMTZwdDsKICBtYXJnaW46IDJweCAwIDAgMDsKfQoKLmNoYXB0ZXItbGVhZCB7CiAgZm9udC1zaXplOiAxMC4ycHQ7CiAgY29sb3I6IHZhcigtLXRleHQtbXV0ZWQpOwogIGZvbnQtc3R5bGU6IGl0YWxpYzsKICBtYXJnaW46IDAgMCAxMnB4IDA7CiAgYnJlYWstYWZ0ZXI6IGF2b2lkOwp9CgoudG9waWMtYmxvY2sgewogIG1hcmdpbi1ib3R0b206IDE0cHg7Cn0KCi50b3BpYy1oZWFkaW5nIHsKICBmb250LXNpemU6IDExLjhwdDsKICBtYXJnaW46IDAgMCA0cHggMDsKICBjb2xvcjogdmFyKC0tYWNjZW50LXN0cm9uZyk7CiAgYnJlYWstYWZ0ZXI6IGF2b2lkOwp9CgouaW5kaWNhdG9yLXBpbGwgewogIGRpc3BsYXk6IGlubGluZS1ibG9jazsKICBmb250LXNpemU6IDhwdDsKICBjb2xvcjogdmFyKC0tYWNjZW50LXN0cm9uZyk7CiAgYmFja2dyb3VuZDogdmFyKC0tYmFkZ2UtYmcpOwogIHBhZGRpbmc6IDJweCA4cHg7CiAgYm9yZGVyLXJhZGl1czogNHB4OwogIG1hcmdpbi1ib3R0b206IDZweDsKICBmb250LXdlaWdodDogNjAwOwogIGJyZWFrLWFmdGVyOiBhdm9pZDsKfQoKLnRvcGljLWJsb2NrIHAgewogIG1hcmdpbjogMCAwIDhweCAwOwogIHRleHQtYWxpZ246IGxlZnQ7Cn0KCi5jYWxsb3V0IHsKICBiYWNrZ3JvdW5kOiB2YXIoLS1iZy1jYWxsb3V0LWFkdmljZSk7CiAgYm9yZGVyLWxlZnQ6IDMuNXB4IHNvbGlkIHZhcigtLWJvcmRlci1jYWxsb3V0LWFkdmljZSk7CiAgcGFkZGluZzogOXB4IDEycHg7CiAgYm9yZGVyLXJhZGl1czogMCA2cHggNnB4IDA7CiAgbWFyZ2luOiA4cHggMCAxMnB4IDA7CiAgYnJlYWstaW5zaWRlOiBhdm9pZDsKfQoKLmNhbGxvdXQud2FybmluZyB7CiAgYmFja2dyb3VuZDogdmFyKC0tYmctY2FsbG91dC13YXJuKTsKICBib3JkZXItbGVmdC1jb2xvcjogdmFyKC0tYm9yZGVyLWNhbGxvdXQtd2Fybik7Cn0KCi5jYWxsb3V0LXRpdGxlIHsKICBmb250LXNpemU6IDguOHB0OwogIGZvbnQtd2VpZ2h0OiA3MDA7CiAgbWFyZ2luLWJvdHRvbTogM3B4Owp9CgouY2FsbG91dCBwIHsKICBtYXJnaW46IDA7CiAgZm9udC1zaXplOiA5LjNwdDsKfQoKLyogOTAtRGF5IFBsYW4gKi8KLnBsYW4tZ3JpZCB7CiAgZGlzcGxheTogZ3JpZDsKICBncmlkLXRlbXBsYXRlLWNvbHVtbnM6IHJlcGVhdCgzLCAxZnIpOwogIGdhcDogMTBweDsKICBtYXJnaW4tYm90dG9tOiAxOHB4OwogIGJyZWFrLWluc2lkZTogYXZvaWQ7Cn0KCi5wbGFuLWNhcmQgewogIGJhY2tncm91bmQ6IHZhcigtLWJnLWNhcmQpOwogIGJvcmRlcjogMXB4IHNvbGlkIHZhcigtLWJvcmRlcik7CiAgYm9yZGVyLXJhZGl1czogOHB4OwogIHBhZGRpbmc6IDEwcHggMTJweDsKfQoKLnBsYW4tY2FyZC10aXRsZSB7CiAgZm9udC1zaXplOiA5LjJwdDsKICBmb250LXdlaWdodDogNzAwOwogIGNvbG9yOiB2YXIoLS1hY2NlbnQtc3Ryb25nKTsKICBtYXJnaW4tYm90dG9tOiA2cHg7Cn0KCi5wbGFuLWNhcmQgdWwgewogIG1hcmdpbjogMDsKICBwYWRkaW5nLWxlZnQ6IDE2cHg7CiAgZm9udC1zaXplOiA4LjhwdDsKfQoKLnBsYW4tY2FyZCBsaSB7CiAgbWFyZ2luLWJvdHRvbTogNHB4Owp9CgovKiBHbG9zc2FyeSwgVXBzZWxsICYgRGlzY2xhaW1lciAqLwouZ2xvc3NhcnktZ3JpZCB7CiAgZGlzcGxheTogZ3JpZDsKICBncmlkLXRlbXBsYXRlLWNvbHVtbnM6IHJlcGVhdCgyLCAxZnIpOwogIGdhcDogOHB4IDE0cHg7CiAgbWFyZ2luLWJvdHRvbTogMTZweDsKfQoKLmdsb3NzYXJ5LWl0ZW0gewogIGJvcmRlci1ib3R0b206IDFweCBzb2xpZCB2YXIoLS1ib3JkZXIpOwogIHBhZGRpbmctYm90dG9tOiA1cHg7CiAgZm9udC1zaXplOiA4LjhwdDsKICBicmVhay1pbnNpZGU6IGF2b2lkOwp9CgouZ2xvc3NhcnktdGVybSB7CiAgZm9udC13ZWlnaHQ6IDcwMDsKICBjb2xvcjogdmFyKC0tYWNjZW50LXN0cm9uZyk7Cn0KCi51cHNlbGwtYm94IHsKICBiYWNrZ3JvdW5kOiB2YXIoLS1iZy10aW50KTsKICBib3JkZXI6IDFweCBzb2xpZCB2YXIoLS1ib3JkZXIpOwogIGJvcmRlci1yYWRpdXM6IDEwcHg7CiAgcGFkZGluZzogMTRweCAxOHB4OwogIG1hcmdpbi1ib3R0b206IDE0cHg7CiAgYnJlYWstaW5zaWRlOiBhdm9pZDsKfQoKLnVwc2VsbC1vcHRpb25zIHsKICBkaXNwbGF5OiBncmlkOwogIGdyaWQtdGVtcGxhdGUtY29sdW1uczogcmVwZWF0KDMsIDFmcik7CiAgZ2FwOiAxMHB4OwogIG1hcmdpbjogMTBweCAwOwp9CgoudXBzZWxsLWl0ZW0gewogIGJhY2tncm91bmQ6IHZhcigtLWJnLXBhZ2UpOwogIGJvcmRlcjogMXB4IHNvbGlkIHZhcigtLWJvcmRlcik7CiAgYm9yZGVyLXJhZGl1czogNnB4OwogIHBhZGRpbmc6IDlweCAxMHB4OwogIGZvbnQtc2l6ZTogOC42cHQ7Cn0KCi51cHNlbGwtaXRlbSBzdHJvbmcgewogIGRpc3BsYXk6IGJsb2NrOwogIGNvbG9yOiB2YXIoLS1hY2NlbnQtc3Ryb25nKTsKICBtYXJnaW4tYm90dG9tOiAzcHg7Cn0KCi5kaXNjbGFpbWVyLWJveCB7CiAgYm9yZGVyLXRvcDogMXB4IHNvbGlkIHZhcigtLWJvcmRlcik7CiAgcGFkZGluZy10b3A6IDEwcHg7CiAgZm9udC1zaXplOiA4LjJwdDsKICBjb2xvcjogdmFyKC0tdGV4dC1tdXRlZCk7CiAgYnJlYWstaW5zaWRlOiBhdm9pZDsKfQo="
EMBEDDED_BRAND_B64 = "ewogICJicmFuZF9uYW1lIjogItCQ0LrQsNC00LXQvNC40Y8g0KHQstC10YLQsCDQlNC20LnQvtGC0LjRiCIsCiAgImF1dGhvcl90aXRsZSI6ICLQn9C10YDRgdC+0L3QsNC70YzQvdGL0Lkg0LDRgdGC0YDQvtC70L7Qs9C40YfQtdGB0LrQuNC5INGA0LDQt9Cx0L7RgCIsCiAgInRhZ2xpbmUiOiAi0K/RgdC90LDRjyDQstC10LTQuNGH0LXRgdC60LDRjyDQsNGB0YLRgNC+0LvQvtCz0LjRjyDQtNC70Y8g0L7RgdC+0LfQvdCw0L3QvdGL0YUg0YDQtdGI0LXQvdC40LkiLAogICJ0aGVtZSI6ICJpdm9yeV9nb2xkIiwKICAidG9uZV9vZl92b2ljZSI6ICJ3YXJtX2V4cGVydCIsCiAgImNvbnRhY3Rfd2Vic2l0ZSI6ICJodHRwczovL2p5b3Rpc2gtc3R1ZGlvLmV4YW1wbGUiLAogICJjb250YWN0X3RlbGVncmFtIjogIkBqeW90aXNoX3N0dWRpb19leGFtcGxlIiwKICAiY29udGFjdF9lbWFpbCI6ICJoZWxsb0BqeW90aXNoLXN0dWRpby5leGFtcGxlIiwKICAicmVwb3J0X2xhbmd1YWdlIjogInJ1IiwKICAiZm9vdGVyX25vdGUiOiAi0JjQvdC00LjQstC40LTRg9Cw0LvRjNC90YvQuSDQutC+0LzQvNC10YDRh9C10YHQutC40Lkg0YDQsNC30LHQvtGAIMK3INCh0LjRgdGC0LXQvNCwINCU0LbQudC+0YLQuNGIICjQm9Cw0YXQuNGA0LgpIiwKICAiZGlzY2xhaW1lcl90ZXh0IjogItCU0LDQvdC90YvQuSDQvtGC0YfRkdGCINGB0L7RgdGC0LDQstC70LXQvSDQvdCwINC+0YHQvdC+0LLQtSDRgtGA0LDQtNC40YbQuNC+0L3QvdC+0Lkg0YHQuNGB0YLQtdC80Ysg0LLQtdC00LjRh9C10YHQutC+0Lkg0LDRgdGC0YDQvtC70L7Qs9C40Lgg0JTQttC50L7RgtC40Ygg0Lgg0L3QvtGB0LjRgiDQuNC90YTQvtGA0LzQsNGG0LjQvtC90L3Qvi3QutC+0L3RgdGD0LvRjNGC0LDRgtC40LLQvdGL0Lkg0YXQsNGA0LDQutGC0LXRgC4g0JDRgdGC0YDQvtC70L7Qs9C40YfQtdGB0LrQuNC5INCw0L3QsNC70LjQtyDQvtC/0LjRgdGL0LLQsNC10YIg0YHQutC70L7QvdC90L7RgdGC0LgsINGA0LXRgdGD0YDRgdC90YvQtSDQv9C10YDQuNC+0LTRiyDQuCDQt9C+0L3RiyDQstC90LjQvNCw0L3QuNGPLCDQvdC+INC90LUg0LfQsNC80LXQvdGP0LXRgiDQvNC10LTQuNGG0LjQvdGB0LrRg9GOINC00LjQsNCz0L3QvtGB0YLQuNC60YMsINC/0YHQuNGF0L7RgtC10YDQsNC/0LjRjiwg0Y7RgNC40LTQuNGH0LXRgdC60YPRjiDQuNC70Lgg0LjQvdCy0LXRgdGC0LjRhtC40L7QvdC90YPRjiDQutC+0L3RgdGD0LvRjNGC0LDRhtC40Y4uINCS0YHQtSDQttC40LfQvdC10L3QvdGL0LUg0YDQtdGI0LXQvdC40Y8g0L/RgNC40L3QuNC80LDRjtGC0YHRjyDQstCw0LzQuCDRgdCy0L7QsdC+0LTQvdC+INC4INC+0YHQvtC30L3QsNC90L3Qvi4iLAogICJ1cHNlbGxfb2ZmZXIiOiB7CiAgICAidGl0bGUiOiAi0KHQu9C10LTRg9GO0YnQuNC5INGI0LDQsyDQtNC70Y8g0YPQs9C70YPQsdC70LXQvdC40Y8iLAogICAgImRlc2NyaXB0aW9uIjogItCd0LDRgtCw0LvRjNC90LDRjyDQutCw0YDRgtCwINC/0L7QutCw0LfRi9Cy0LDQtdGCINCy0LDRiCDQu9C40YfQvdGL0Lkg0YTRg9C90LTQsNC80LXQvdGCLiDQmtC+0LPQtNCwINC30LDRhdC+0YfQtdGC0YHRjyDRg9Cy0LjQtNC10YLRjCDQtNC40L3QsNC80LjQutGDINCyINGB0L7RjtC30LUg0LjQu9C4INC/0LvQsNC90LjRgNC+0LLQsNGC0Ywg0LPQvtC0LCDQstGL0LHQtdGA0LjRgtC1INC/0L7QtNGF0L7QtNGP0YnQtdC1INC/0YDQvtC00L7Qu9C20LXQvdC40LU6IiwKICAgICJvcHRpb25zIjogWwogICAgICB7CiAgICAgICAgIm5hbWUiOiAi0KHQvtCy0LzQtdGB0YLQuNC80L7RgdGC0Ywg0L/QsNGA0YsgKNCS0LjQstCw0YXQsC3QodC40L3QsNGB0YLRgNC40Y8pIiwKICAgICAgICAic3VtbWFyeSI6ICLQk9C70YPQsdC+0LrQuNC5INGA0LDQt9Cx0L7RgCDRjdC80L7RhtC40L7QvdCw0LvRjNC90L7Qs9C+INGA0LXQt9C+0L3QsNC90YHQsCwg0JDRiNGC0LDQutGD0YLRiyAoMzYg0LHQsNC70LvQvtCyKSwg0L7QsdGJ0LjRhSDQt9Cw0LTQsNGHINC4INGB0LjQvdGF0YDQvtC90LjQt9Cw0YbQuNC4INC/0LXRgNC40L7QtNC+0LIg0LTQstGD0YUg0L/QsNGA0YLQvdGR0YDQvtCyLiIKICAgICAgfSwKICAgICAgewogICAgICAgICJuYW1lIjogItCh0LXQvNC10LnQvdCw0Y8g0YHQuNGB0YLQtdC80LAg0Lgg0LrQsNGA0YLQsCDRgNC10LHRkdC90LrQsCIsCiAgICAgICAgInN1bW1hcnkiOiAi0J/QvtC90LjQvNCw0L3QuNC1INGC0LDQu9Cw0L3RgtC+0LIg0LTQtdGC0LXQuSwg0YHRgtC40LvRjyDQv9C+0LTQtNC10YDQttC60Lgg0LIg0YHQtdC80YzQtSDQuCDQvtCx0YnQuNGFINGA0LXRgdGD0YDRgdC90YvRhSDRhtC40LrQu9C+0LIuIgogICAgICB9LAogICAgICB7CiAgICAgICAgIm5hbWUiOiAi0J/QtdGA0YHQvtC90LDQu9GM0L3Ri9C5INC/0YDQvtCz0L3QvtC3INC90LAg0LPQvtC0ICjQktCw0YDRiNCw0L/RhdCw0LvQsCArINCT0L7Rh9Cw0YDQsCkiLAogICAgICAgICJzdW1tYXJ5IjogItCf0L7QvNC10YHRj9GH0L3QsNGPINC60LDRgNGC0LAg0LLQvtC30LzQvtC20L3QvtGB0YLQtdC5LCDQsdC70LDQs9C+0L/RgNC40Y/RgtC90YvRhSDQvtC60L7QvSDQtNC70Y8g0YHQtNC10LvQvtC6LCDQv9C10YDQtdC10LfQtNCwINC4INCy0LDQttC90YvRhSDRgdGC0LDRgNGC0L7Qsi4iCiAgICAgIH0KICAgIF0sCiAgICAiY3RhX3RleHQiOiAi0J3QsNC/0LjRiNC40YLQtSDQsiBUZWxlZ3JhbSDQtNC70Y8g0L/QvtC00LHQvtGA0LAg0YPQtNC+0LHQvdC+0LPQviDRhNC+0YDQvNCw0YLQsCDQv9GA0L7QtNC+0LvQttC10L3QuNGPLiIKICB9Cn0K"

SIGN_NAMES_RU = {
    1: "Овен", 2: "Телец", 3: "Близнецы", 4: "Рак",
    5: "Лев", 6: "Дева", 7: "Весы", 8: "Скорпион",
    9: "Стрелец", 10: "Козерог", 11: "Водолей", 12: "Рыбы",
}

SHORT_PLANET_RU = {
    "Sun": "Сл", "Moon": "Лн", "Mars": "Мр", "Mercury": "Мк",
    "Jupiter": "Юп", "Venus": "Вн", "Saturn": "Ст", "Rahu": "Ра", "Ketu": "Ке",
}

DIGNITY_RU_MAP = {
    "exalted": "Экзальтация",
    "moolatrikona": "Мулатрикона",
    "own_sign": "Собств. знак",
    "great_friend": "Большой друг",
    "friend": "Друг",
    "neutral": "Нейтрально",
    "enemy": "Враг",
    "great_enemy": "Сильн. враг",
    "debilitated": "Падение",
}

HOUSE_COORDS = {
    1:  {"signX": 200, "signY": 178, "textX": 200, "textY": 96,  "maxPerRow": 2},
    2:  {"signX": 105, "signY": 88,  "textX": 105, "textY": 42,  "maxPerRow": 2},
    3:  {"signX": 84,  "signY": 108, "textX": 42,  "textY": 102, "maxPerRow": 1},
    4:  {"signX": 176, "signY": 204, "textX": 98,  "textY": 196, "maxPerRow": 2},
    5:  {"signX": 84,  "signY": 298, "textX": 42,  "textY": 294, "maxPerRow": 1},
    6:  {"signX": 105, "signY": 318, "textX": 105, "textY": 356, "maxPerRow": 2},
    7:  {"signX": 200, "signY": 226, "textX": 200, "textY": 298, "maxPerRow": 2},
    8:  {"signX": 295, "signY": 318, "textX": 295, "textY": 356, "maxPerRow": 2},
    9:  {"signX": 316, "signY": 298, "textX": 358, "textY": 294, "maxPerRow": 1},
    10: {"signX": 224, "signY": 204, "textX": 302, "textY": 196, "maxPerRow": 2},
    11: {"signX": 316, "signY": 108, "textX": 358, "textY": 102, "maxPerRow": 1},
    12: {"signX": 295, "signY": 88,  "textX": 295, "textY": 42,  "maxPerRow": 2},
}


def esc(value) -> str:
    if value is None:
        return ""
    return html_lib.escape(str(value), quote=True)


def validate_inputs(chart: dict, content: dict) -> None:
    missing = [k for k in ("lagna", "planets", "panchanga", "vimshottari_dasha") if k not in chart]
    if missing:
        raise ValueError(f"В chart.json отсутствуют обязательные поля: {', '.join(missing)}")
    if not isinstance(chart.get("planets"), list) or len(chart["planets"]) != 9:
        raise ValueError("В chart.json поле planets должно содержать ровно 9 планет.")
    if not isinstance(content.get("chapters"), list):
        raise ValueError("В content.json отсутствует список chapters.")


def format_planet_tag(planet: dict, is_d9: bool = False) -> str:
    label = planet.get("short_ru") or SHORT_PLANET_RU.get(planet.get("code", ""), "??")
    suffix = ""
    if planet.get("retrograde") and planet.get("code") not in ("Rahu", "Ketu"):
        suffix += "(R)"
    if not is_d9:
        if planet.get("dignity") == "exalted":
            suffix += "↑"
        elif planet.get("dignity") == "debilitated":
            suffix += "↓"
        if planet.get("combust"):
            suffix += "°"
    return f"{label}{suffix}"


def build_north_indian_svg(asc_sign_num: int, planets: list, is_d9: bool = False) -> str:
    houses = {}
    for h in range(1, 13):
        sign_num = ((asc_sign_num - 1 + (h - 1)) % 12) + 1
        houses[h] = {"sign_num": sign_num, "items": []}

    for p in planets:
        p_sign = p.get("d9_sign_num") if is_d9 else p.get("sign_num")
        if not p_sign:
            continue
        house_num = ((p_sign - asc_sign_num + 12) % 12) + 1
        houses[house_num]["items"].append(format_planet_tag(p, is_d9))

    lines = [
        '<svg class="chart-svg" viewBox="0 0 400 400" xmlns="http://www.w3.org/2000/svg" role="img">',
        '  <rect x="10" y="10" width="380" height="380" fill="var(--chart-fill)" stroke="var(--chart-stroke)" stroke-width="2.2"/>',
        '  <line x1="10" y1="10" x2="390" y2="390" stroke="var(--chart-stroke)" stroke-width="1.5"/>',
        '  <line x1="390" y1="10" x2="10" y2="390" stroke="var(--chart-stroke)" stroke-width="1.5"/>',
        '  <polygon points="200,10 10,200 200,390 390,200" fill="none" stroke="var(--chart-stroke)" stroke-width="1.8"/>',
    ]

    for h in range(1, 13):
        cfg = HOUSE_COORDS[h]
        h_data = houses[h]
        lines.append(
            f'  <text x="{cfg["signX"]}" y="{cfg["signY"]}" text-anchor="middle" font-size="11" '
            f'font-weight="700" fill="var(--accent-strong)" font-family="DejaVu Sans, Segoe UI, Arial, sans-serif">{h_data["sign_num"]}</text>'
        )
        items = h_data["items"]
        if items:
            max_r = cfg["maxPerRow"]
            rows = [" ".join(items[i : i + max_r]) for i in range(0, len(items), max_r)]
            line_h = 14
            start_y = cfg["textY"] - ((len(rows) - 1) * line_h) / 2.0
            for idx, row_text in enumerate(rows):
                y_pos = round(start_y + idx * line_h)
                lines.append(
                    f'  <text x="{cfg["textX"]}" y="{y_pos}" text-anchor="middle" font-size="11.5" '
                    f'font-weight="600" fill="var(--text-main)" font-family="DejaVu Sans, Segoe UI, Arial, sans-serif">{esc(row_text)}</text>'
                )

    lines.append("</svg>")
    return "\n".join(lines)


def render_html(chart: dict, content: dict, brand: dict, css_text: str) -> str:
    theme = brand.get("theme", "ivory_gold")
    subject = chart.get("subject", {})
    lagna = chart.get("lagna", {})
    panchanga = chart.get("panchanga", {})
    dashas = chart.get("vimshottari_dasha", {})
    confidence = subject.get("time_confidence", "A")
    is_chandra_mode = confidence == "C"

    conf_labels = {
        "A": "Высокая точность (A): D1 + D9 + D10",
        "B": "Приблизительное время (B): требуется учёт границ",
        "C": "Время неизвестно (C): разбор от Луны и Солнца",
    }

    moon_planet = next((p for p in chart["planets"] if p.get("code") == "Moon"), None)
    d1_asc = (moon_planet["sign_num"] if moon_planet else 1) if is_chandra_mode else lagna["sign_num"]
    d1_title = "Лунная карта (Чандра-Лагна)" if is_chandra_mode else "Карта рождения D1 (Раши)"
    d1_sub = (
        f"Отсчёт от знака Луны: {SIGN_NAMES_RU.get(d1_asc, '')}"
        if is_chandra_mode
        else f"Восходящий знак: {lagna.get('sign_ru', '')} ({lagna.get('degree_formatted') or str(lagna.get('degree', '')) + '°'})"
    )
    d1_svg = build_north_indian_svg(d1_asc, chart["planets"], is_d9=False)

    if not is_chandra_mode and lagna.get("d9_lagna_sign_num"):
        d9_asc = lagna["d9_lagna_sign_num"]
        d9_svg = build_north_indian_svg(d9_asc, chart["planets"], is_d9=True)
        d9_block = f"""
        <div class="chart-box">
          <div class="chart-box-title">Карта зрелости и брака D9 (Навамша)</div>
          <div class="chart-box-subtitle">Лагна D9: {esc(lagna.get('d9_lagna_sign_ru') or SIGN_NAMES_RU.get(d9_asc, ''))}</div>
          {d9_svg}
        </div>"""
    else:
        d9_block = """
        <div class="chart-box">
          <div class="chart-box-title">Режим без времени рождения</div>
          <div class="chart-box-subtitle">Карта D9 (Навамша) не строится</div>
          <div style="padding: 48px 14px; font-size: 9pt; color: var(--text-muted); text-align: left;">
            Для построения дробных карт D9 и сетки домов от Асцендента необходимо точное время рождения.
            В этом отчёте аналитика опирается на ритмы дня рождения, Чандра-Лагну и положение планет в знаках.
          </div>
        </div>"""

    planet_rows = []
    for p in chart["planets"]:
        flags = []
        if p.get("retrograde") and p.get("code") not in ("Rahu", "Ketu"):
            flags.append("R")
        if p.get("combust"):
            flags.append("Сожж.")
        if p.get("vargottama"):
            flags.append("Варготтама")
        if p.get("chara_karaka"):
            flags.append(p["chara_karaka"])
        dig_ru = p.get("dignity_ru") or DIGNITY_RU_MAP.get(p.get("dignity", ""), p.get("dignity", ""))
        tag_html = f' <span class="tag">{esc(" · ".join(flags))}</span>' if flags else ""
        deg_str = p.get("degree_formatted") or f"{float(p.get('degree', 0)):.2f}°"
        d9_str = "—" if is_chandra_mode or not p.get("d9_sign_num") else esc(p.get("d9_sign_ru") or SIGN_NAMES_RU.get(p["d9_sign_num"], ""))
        planet_rows.append(
            f"<tr><td><strong>{esc(p.get('code_ru'))}</strong>{tag_html}</td>"
            f"<td>{esc(p.get('sign_ru'))}</td><td>{esc(deg_str)}</td>"
            f"<td>{'—' if is_chandra_mode else esc(p.get('house'))}</td>"
            f"<td>{esc(p.get('nakshatra'))} ({esc(p.get('pada'))})</td>"
            f"<td>{esc(dig_ru)}</td><td>{d9_str}</td></tr>"
        )

    dasha_rows = [
        f"<tr><td><strong>{esc(d.get('mahadasha'))} / {esc(d.get('antardasha'))}</strong></td>"
        f"<td>{esc(d.get('start'))} — {esc(d.get('end'))}</td><td>{esc(d.get('theme'))}</td></tr>"
        for d in dashas.get("timeline_3_5_years", [])
    ]

    yogas = chart.get("yogas") or []
    yogas_html = ""
    if yogas:
        items = "".join(
            f"<li><strong>{esc(y.get('name'))}</strong> ({esc(', '.join(y.get('planets') or []))}): {esc(y.get('summary'))}</li>"
            for y in yogas
        )
        yogas_html = f'<div class="summary-box" style="margin-top: 12px;"><div class="section-eyebrow">Ключевые комбинации (Йоги карты)</div><ul class="bullet-list">{items}</ul></div>'

    qs = content.get("quick_summary", {})
    qs_bullets = "".join(f"<li>{esc(b)}</li>" for b in qs.get("key_bullets", []))

    chapters_html = []
    for ch in content.get("chapters", []):
        secs_html = []
        for sec in ch.get("sections", []):
            paras = "".join(f"<p>{esc(p)}</p>" for p in sec.get("paragraphs", []))
            callout_html = ""
            if sec.get("callout"):
                c = sec["callout"]
                c_cls = "warning" if c.get("type") == "warning" else ""
                callout_html = f'<div class="callout {c_cls}"><div class="callout-title">{esc(c.get("title"))}</div><p>{esc(c.get("text"))}</p></div>'
            badge = f'<div class="indicator-pill">{esc(sec["indicator_badge"])}</div>' if sec.get("indicator_badge") else ""
            secs_html.append(f'<div class="topic-block"><h3 class="topic-heading">{esc(sec.get("heading"))}</h3>{badge}{paras}{callout_html}</div>')
        lead = f'<p class="chapter-lead">{esc(ch["lead"])}</p>' if ch.get("lead") else ""
        chapters_html.append(
            f'<section class="chapter"><div class="chapter-header"><div class="chapter-num">Глава {esc(ch.get("number", ""))}</div>'
            f'<h2 class="chapter-title">{esc(ch.get("title"))}</h2></div>{lead}{"".join(secs_html)}</section>'
        )

    plan_html = ""
    if content.get("plan_90_days"):
        cards = "".join(
            f'<div class="plan-card"><div class="plan-card-title">{esc(ph.get("phase"))}</div>'
            f'<ul>{"".join(f"<li>{esc(a)}</li>" for a in ph.get("actions", []))}</ul></div>'
            for ph in content["plan_90_days"]
        )
        plan_html = f'<section class="chapter"><div class="chapter-header"><div class="chapter-num">Практикум</div><h2 class="chapter-title">План гармоничных шагов на 90 дней</h2></div><div class="plan-grid">{cards}</div></section>'

    glossary_html = ""
    if content.get("glossary"):
        g_items = "".join(
            f'<div class="glossary-item"><span class="glossary-term">{esc(g.get("term"))}:</span> {esc(g.get("meaning"))}</div>'
            for g in content["glossary"]
        )
        glossary_html = f'<section class="chapter"><div class="chapter-header"><div class="chapter-num">Справочник</div><h2 class="chapter-title">Краткий глоссарий терминов</h2></div><div class="glossary-grid">{g_items}</div></section>'

    upsell = brand.get("upsell_offer") or {}
    upsell_html = ""
    if upsell.get("title"):
        opts = "".join(
            f'<div class="upsell-item"><strong>{esc(o.get("name"))}</strong><span>{esc(o.get("summary"))}</span></div>'
            for o in upsell.get("options", [])
        )
        upsell_html = (
            f'<div class="upsell-box"><div class="section-eyebrow">Продолжение работы</div>'
            f'<h3 style="margin-bottom: 4px;">{esc(upsell.get("title"))}</h3>'
            f'<p style="margin: 0 0 8px 0; font-size: 9.2pt;">{esc(upsell.get("description"))}</p>'
            f'<div class="upsell-options">{opts}</div>'
            f'<div style="font-size: 9pt; font-weight: 600; color: var(--accent-strong);">{esc(upsell.get("cta_text", ""))} {esc(brand.get("contact_telegram", ""))}</div></div>'
        )

    banner = f'<div class="accuracy-banner">{esc(content["time_accuracy_banner"])}</div>' if content.get("time_accuracy_banner") else ""
    time_str = f", {subject['birth_time']}" if subject.get("birth_time") else " (время не указано)"
    dasha_table = (
        f'<table class="data-table"><thead><tr><th>Период (Махадаша / Антардаша)</th><th>Даты</th><th>Ключевая тема периода</th></tr></thead><tbody>{"".join(dasha_rows)}</tbody></table>'
        if dasha_rows else ""
    )

    return f"""<!DOCTYPE html>
<html lang="ru" data-theme="{esc(theme)}" data-footer="{esc(brand.get('footer_note') or brand.get('brand_name', ''))}">
<head>
  <meta charset="UTF-8">
  <title>{esc(content.get('report_title', 'Гороскоп Джйотиш'))} — {esc(subject.get('name', ''))}</title>
  <style>{css_text}</style>
</head>
<body>
  <section class="cover-page">
    <div>
      <div class="cover-brand">{esc(brand.get('brand_name', 'Джйотиш Студия'))}</div>
      <div class="cover-tagline">{esc(brand.get('tagline', ''))}</div>
    </div>
    <div class="cover-hero">
      <div class="cover-kicker">{esc(brand.get('author_title', 'Ведическая астрология Джйотиш'))}</div>
      <h1 class="cover-title">{esc(content.get('report_title', 'Персональный гороскоп Джйотиш'))}</h1>
      <div class="cover-client-name">{esc(subject.get('name', 'Клиент'))}</div>
      <p class="cover-subtitle">{esc(content.get('report_subtitle', ''))}</p>
    </div>
    <div>
      <div class="cover-card">
        <div class="cover-meta-grid">
          <div><div class="cover-meta-label">Дата и время рождения</div><div class="cover-meta-value">{esc(subject.get('birth_date', ''))}{esc(time_str)}</div></div>
          <div><div class="cover-meta-label">Место рождения</div><div class="cover-meta-value">{esc(subject.get('birth_place', ''))}</div></div>
          <div><div class="cover-meta-label">Система расчёта</div><div class="cover-meta-value">Сидерический зодиак · Лахири · Whole Sign</div></div>
          <div><div class="cover-meta-label">Точность исходных данных</div><div class="cover-meta-value">{esc(conf_labels.get(confidence, confidence))}</div></div>
        </div>
      </div>
      <div class="cover-footer" style="margin-top: 14px;">
        <span>{esc(brand.get('contact_website', ''))} {esc(brand.get('contact_telegram', ''))}</span>
        <span>Дата выпуска: {esc(content.get('generated_date', ''))}</span>
      </div>
    </div>
  </section>
  <main class="content-wrap">
    {banner}
    <section class="summary-box">
      <div class="section-eyebrow">Ваша карта за 2 минуты</div>
      <h2 class="summary-headline">{esc(qs.get('headline', ''))}</h2>
      <div class="summary-cards">
        <div class="mini-card"><div class="mini-card-title">Главная опора</div><p>{esc(qs.get('superpower', ''))}</p></div>
        <div class="mini-card"><div class="mini-card-title">Зона роста</div><p>{esc(qs.get('growth_zone', ''))}</p></div>
        <div class="mini-card"><div class="mini-card-title">Вектор периода</div><p>{esc(qs.get('year_focus', ''))}</p></div>
      </div>
      {f'<ul class="bullet-list">{qs_bullets}</ul>' if qs_bullets else ''}
    </section>
    <section class="charts-section">
      <div class="section-eyebrow">Астрологический паспорт</div>
      <h2 style="font-size: 15pt; margin-bottom: 10px;">Натальная геометрия и положение планет</h2>
      <div class="panchanga-bar">
        <div class="panchanga-cell"><div class="panchanga-label">День (Вара)</div><div class="panchanga-val">{esc(panchanga.get('vara'))}</div></div>
        <div class="panchanga-cell"><div class="panchanga-label">Лунные сутки</div><div class="panchanga-val">{esc(panchanga.get('tithi'))}</div></div>
        <div class="panchanga-cell"><div class="panchanga-label">Накшатра Луны</div><div class="panchanga-val">{esc(panchanga.get('nakshatra'))} ({esc(panchanga.get('pada'))})</div></div>
        <div class="panchanga-cell"><div class="panchanga-label">Йога</div><div class="panchanga-val">{esc(panchanga.get('yoga') or '—')}</div></div>
        <div class="panchanga-cell"><div class="panchanga-label">Текущая Даша</div><div class="panchanga-val">{esc(dashas.get('current_mahadasha', {}).get('lord_ru', ''))} / {esc(dashas.get('current_antardasha', {}).get('lord_ru', ''))}</div></div>
      </div>
      <div class="charts-grid">
        <div class="chart-box"><div class="chart-box-title">{esc(d1_title)}</div><div class="chart-box-subtitle">{esc(d1_sub)}</div>{d1_svg}</div>
        {d9_block}
      </div>
      <table class="data-table">
        <thead><tr><th>Планета</th><th>Знак (D1)</th><th>Градус</th><th>Дом</th><th>Накшатра (Пада)</th><th>Состояние</th><th>Знак (D9)</th></tr></thead>
        <tbody>{''.join(planet_rows)}</tbody>
      </table>
      {dasha_table}
      {yogas_html}
    </section>
    {''.join(chapters_html)}
    {plan_html}
    {glossary_html}
    {upsell_html}
    <div class="disclaimer-box"><strong>Важное примечание:</strong> {esc(brand.get('disclaimer_text', ''))}</div>
  </main>
</body>
</html>"""


def find_cyrillic_ttf() -> str | None:
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSans.ttf",
        "C:\\Windows\\Fonts\\arial.ttf",
        "C:\\Windows\\Fonts\\segoeui.ttf",
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/Library/Fonts/Arial.ttf",
    ]
    for path_str in candidates:
        if os.path.exists(path_str):
            return path_str
    return None


def render_with_reportlab(chart: dict, content: dict, brand: dict, output_pdf: Path) -> None:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    from reportlab.lib import colors

    font_path = find_cyrillic_ttf()
    if not font_path:
        raise RuntimeError("Не найден системный TTF-шрифт с поддержкой кириллицы для ReportLab.")
    pdfmetrics.registerFont(TTFont("CyrSans", font_path))

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("CyrTitle", parent=styles["Title"], fontName="CyrSans", fontSize=20, leading=26, spaceAfter=10)
    h1_style = ParagraphStyle("CyrH1", parent=styles["Heading1"], fontName="CyrSans", fontSize=14, leading=19, spaceBefore=12, spaceAfter=6)
    h2_style = ParagraphStyle("CyrH2", parent=styles["Heading2"], fontName="CyrSans", fontSize=11.5, leading=15, spaceBefore=8, spaceAfter=4)
    body_style = ParagraphStyle("CyrBody", parent=styles["Normal"], fontName="CyrSans", fontSize=9.8, leading=14.5, spaceAfter=6)

    doc = SimpleDocTemplate(str(output_pdf), pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=18 * mm, bottomMargin=18 * mm)
    story = []
    subj = chart.get("subject", {})

    story.append(Paragraph(esc(brand.get("brand_name", "Джйотиш Студия")), body_style))
    story.append(Paragraph(esc(content.get("report_title", "Персональный гороскоп Джйотиш")), title_style))
    story.append(Paragraph(f"{esc(subj.get('name', ''))} · {esc(subj.get('birth_date', ''))} · {esc(subj.get('birth_place', ''))}", body_style))
    story.append(Spacer(1, 10))

    rows = [["Планета", "Знак", "Градус", "Дом", "Накшатра"]]
    for p in chart["planets"]:
        rows.append([p.get("code_ru", ""), p.get("sign_ru", ""), p.get("degree_formatted", ""), str(p.get("house", "—")), p.get("nakshatra", "")])
    tbl = Table(rows, repeatRows=1)
    tbl.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, -1), "CyrSans"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F2EADF")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#DFD4C3")),
    ]))
    story.append(tbl)
    story.append(Spacer(1, 12))

    for ch in content.get("chapters", []):
        story.append(Paragraph(f"Глава {esc(ch.get('number', ''))}. {esc(ch.get('title', ''))}", h1_style))
        if ch.get("lead"):
            story.append(Paragraph(esc(ch["lead"]), body_style))
        for sec in ch.get("sections", []):
            story.append(Paragraph(esc(sec.get("heading", "")), h2_style))
            for para in sec.get("paragraphs", []):
                story.append(Paragraph(esc(para), body_style))

    story.append(Spacer(1, 10))
    story.append(Paragraph(esc(brand.get("disclaimer_text", "")), body_style))
    doc.build(story)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Сборка коммерческого PDF-отчёта Джйотиш. Поддерживает 3 аргумента (chart content output.pdf) или 4 (chart content brand.json output.pdf)."
    )
    parser.add_argument("chart", help="Путь к chart.json")
    parser.add_argument("content", help="Путь к content.json")
    parser.add_argument("third", help="Путь к brand_profile.json (или к output.pdf, если brand опущен)")
    parser.add_argument("fourth", nargs="?", help="Путь к итоговому PDF (при передаче brand_profile.json)")
    parser.add_argument("--html", help="Дополнительный путь для сохранения HTML")
    args = parser.parse_args()

    if args.fourth is None:
        brand_arg = None
        out_pdf_arg = args.third
    else:
        brand_arg = args.third
        out_pdf_arg = args.fourth

    chart = json.loads(Path(args.chart).read_text(encoding="utf-8"))
    content = json.loads(Path(args.content).read_text(encoding="utf-8"))

    if brand_arg and brand_arg.lower() != "default" and Path(brand_arg).exists():
        brand = json.loads(Path(brand_arg).read_text(encoding="utf-8"))
    elif EMBEDDED_BRAND_B64:
        brand = json.loads(base64.b64decode(EMBEDDED_BRAND_B64).decode("utf-8"))
    else:
        default_brand = ROOT_DIR / "config" / "brand_profile.example.json"
        brand = json.loads(default_brand.read_text(encoding="utf-8")) if default_brand.exists() else {}

    validate_inputs(chart, content)

    css_path = ROOT_DIR / "templates" / "report-styles.css"
    if not css_path.exists():
        css_path = Path("report-styles.css")
    if css_path.exists():
        css_text = css_path.read_text(encoding="utf-8")
    elif EMBEDDED_CSS_B64:
        css_text = base64.b64decode(EMBEDDED_CSS_B64).decode("utf-8")
    else:
        css_text = ""

    html_str = render_html(chart, content, brand, css_text)
    out_pdf = Path(out_pdf_arg).resolve()
    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    out_html = Path(args.html).resolve() if args.html else out_pdf.with_suffix(".html")
    out_html.write_text(html_str, encoding="utf-8")

    try:
        from weasyprint import HTML  # type: ignore
        HTML(string=html_str, base_url=str(ROOT_DIR)).write_pdf(str(out_pdf))
        print(f"PDF успешно создан через WeasyPrint: {out_pdf}")
        return
    except ImportError:
        pass

    try:
        render_with_reportlab(chart, content, brand, out_pdf)
        print(f"PDF создан через ReportLab fallback: {out_pdf} (полный HTML с SVG-картами: {out_html})")
        return
    except Exception as exc:
        print(
            f"Не удалось сгенерировать PDF напрямую ({exc}). Print-ready HTML сохранён: {out_html}. "
            "Откройте HTML в браузере и выберите «Печать -> Сохранить как PDF».",
            file=sys.stderr,
        )
        sys.exit(0)


if __name__ == "__main__":
    main()

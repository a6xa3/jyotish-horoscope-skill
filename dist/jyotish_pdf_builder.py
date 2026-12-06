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
import math
import os
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent

# Optional embedded fallbacks injected by scripts/build_dist.mjs for standalone distribution
EMBEDDED_CSS_B64 = "LyogPT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT0NCiAgIEp5b3Rpc2ggSG9yb3Njb3BlIFNraWxsIOKAlCBFZGl0b3JpYWwgUERGIFByaW50IFN0eWxlc2hlZXQgKEE0LCBDeXJpbGxpYy1zYWZlKQ0KICAgPT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT0gKi8NCg0KOnJvb3QsDQpbZGF0YS10aGVtZT0iaXZvcnlfZ29sZCJdIHsNCiAgLS1iZy1wYWdlOiAjZmZmZmZmOw0KICAtLWJnLWNvdmVyOiAjZmFmN2YyOw0KICAtLWJnLWNhcmQ6ICNmY2ZhZjY7DQogIC0tYmctdGludDogI2YzZWNlMDsNCiAgLS1iZy1jYWxsb3V0LWFkdmljZTogI2Y0ZjdmMjsNCiAgLS1ib3JkZXItY2FsbG91dC1hZHZpY2U6ICM1ZTdhNTY7DQogIC0tYmctY2FsbG91dC13YXJuOiAjZmRmNmVlOw0KICAtLWJvcmRlci1jYWxsb3V0LXdhcm46ICNiNTZmMmE7DQogIC0tdGV4dC1tYWluOiAjMWYyNDJiOw0KICAtLXRleHQtbXV0ZWQ6ICM1YjYyNmQ7DQogIC0tYWNjZW50OiAjOWE3MjI4Ow0KICAtLWFjY2VudC1zdHJvbmc6ICM2ZTRlMTQ7DQogIC0tYm9yZGVyOiAjZGZkNGMzOw0KICAtLWNoYXJ0LXN0cm9rZTogIzhjNjcyNDsNCiAgLS1jaGFydC1maWxsOiAjZmRmYWY1Ow0KICAtLWJhZGdlLWJnOiAjZWZlNmQ1Ow0KfQ0KDQpbZGF0YS10aGVtZT0ibWlkbmlnaHRfY29zbW9zIl0gew0KICAtLWJnLXBhZ2U6ICNmZmZmZmY7DQogIC0tYmctY292ZXI6ICMxNTFjMzA7DQogIC0tYmctY2FyZDogI2Y3ZjlmYzsNCiAgLS1iZy10aW50OiAjZWRmMWY4Ow0KICAtLWJnLWNhbGxvdXQtYWR2aWNlOiAjZWZmNWZiOw0KICAtLWJvcmRlci1jYWxsb3V0LWFkdmljZTogIzNiNWI5ZDsNCiAgLS1iZy1jYWxsb3V0LXdhcm46ICNmZGY0ZWY7DQogIC0tYm9yZGVyLWNhbGxvdXQtd2FybjogI2I4NWMzODsNCiAgLS10ZXh0LW1haW46ICMxODIwMzI7DQogIC0tdGV4dC1tdXRlZDogIzUyNWQ3MzsNCiAgLS1hY2NlbnQ6ICMyYzRhODc7DQogIC0tYWNjZW50LXN0cm9uZzogIzE5MmI1MjsNCiAgLS1ib3JkZXI6ICNjZmQ4ZTg7DQogIC0tY2hhcnQtc3Ryb2tlOiAjMmM0YTg3Ow0KICAtLWNoYXJ0LWZpbGw6ICNmOWZiZmY7DQogIC0tYmFkZ2UtYmc6ICNlM2VhZjY7DQp9DQoNCltkYXRhLXRoZW1lPSJtaW5pbWFsX3NhbmQiXSB7DQogIC0tYmctcGFnZTogI2ZmZmZmZjsNCiAgLS1iZy1jb3ZlcjogI2Y4ZjRlZjsNCiAgLS1iZy1jYXJkOiAjZmNmYWY3Ow0KICAtLWJnLXRpbnQ6ICNmMmViZTM7DQogIC0tYmctY2FsbG91dC1hZHZpY2U6ICNmNGY2ZjM7DQogIC0tYm9yZGVyLWNhbGxvdXQtYWR2aWNlOiAjNWI3MjVlOw0KICAtLWJnLWNhbGxvdXQtd2FybjogI2ZiZjJlZTsNCiAgLS1ib3JkZXItY2FsbG91dC13YXJuOiAjYTg1ZDNiOw0KICAtLXRleHQtbWFpbjogIzIyMjIyMjsNCiAgLS10ZXh0LW11dGVkOiAjNjY2MTViOw0KICAtLWFjY2VudDogI2E4NWQzYjsNCiAgLS1hY2NlbnQtc3Ryb25nOiAjNzgzZDIzOw0KICAtLWJvcmRlcjogI2UyZDhjZDsNCiAgLS1jaGFydC1zdHJva2U6ICM5NjUyMzM7DQogIC0tY2hhcnQtZmlsbDogI2ZkZmJmODsNCiAgLS1iYWRnZS1iZzogI2VmZTRkYTsNCn0NCg0KQHBhZ2Ugew0KICBzaXplOiBBNDsNCiAgbWFyZ2luOiAxOG1tIDE2bW0gMThtbSAxNm1tOw0KICBAYm90dG9tLWxlZnQgew0KICAgIGNvbnRlbnQ6IGF0dHIoZGF0YS1mb290ZXIpOw0KICAgIGZvbnQtZmFtaWx5OiAiU2Vnb2UgVUkiLCAiRGVqYVZ1IFNhbnMiLCBBcmlhbCwgc2Fucy1zZXJpZjsNCiAgICBmb250LXNpemU6IDhwdDsNCiAgICBjb2xvcjogIzc3Nzc3NzsNCiAgfQ0KICBAYm90dG9tLXJpZ2h0IHsNCiAgICBjb250ZW50OiAi0KHRgtGALiAiIGNvdW50ZXIocGFnZSk7DQogICAgZm9udC1mYW1pbHk6ICJTZWdvZSBVSSIsICJEZWphVnUgU2FucyIsIEFyaWFsLCBzYW5zLXNlcmlmOw0KICAgIGZvbnQtc2l6ZTogOHB0Ow0KICAgIGNvbG9yOiAjNzc3Nzc3Ow0KICB9DQp9DQoNCkBwYWdlIDpmaXJzdCB7DQogIG1hcmdpbjogMDsNCiAgQGJvdHRvbS1sZWZ0IHsgY29udGVudDogbm9uZTsgfQ0KICBAYm90dG9tLXJpZ2h0IHsgY29udGVudDogbm9uZTsgfQ0KfQ0KDQoqIHsNCiAgYm94LXNpemluZzogYm9yZGVyLWJveDsNCn0NCg0KaHRtbCwNCmJvZHkgew0KICBtYXJnaW46IDA7DQogIHBhZGRpbmc6IDA7DQogIGJhY2tncm91bmQ6IHZhcigtLWJnLXBhZ2UpOw0KICBjb2xvcjogdmFyKC0tdGV4dC1tYWluKTsNCiAgZm9udC1mYW1pbHk6ICJTZWdvZSBVSSIsICJJbnRlciIsICJEZWphVnUgU2FucyIsIEFyaWFsLCBzYW5zLXNlcmlmOw0KICBmb250LXNpemU6IDEwcHQ7DQogIGxpbmUtaGVpZ2h0OiAxLjU0Ow0KICAtd2Via2l0LXByaW50LWNvbG9yLWFkanVzdDogZXhhY3Q7DQogIHByaW50LWNvbG9yLWFkanVzdDogZXhhY3Q7DQp9DQoNCmgxLCBoMiwgaDMsIC5zZXJpZiB7DQogIGZvbnQtZmFtaWx5OiBHZW9yZ2lhLCAiUFQgU2VyaWYiLCAiRGVqYVZ1IFNlcmlmIiwgIlRpbWVzIE5ldyBSb21hbiIsIHNlcmlmOw0KICBjb2xvcjogdmFyKC0tdGV4dC1tYWluKTsNCiAgbWFyZ2luLXRvcDogMDsNCn0NCg0KLyogQ292ZXIgUGFnZSAqLw0KLmNvdmVyLXBhZ2Ugew0KICBtaW4taGVpZ2h0OiAyOTZtbTsNCiAgcGFkZGluZzogMjhtbSAyMm1tIDIybW0gMjJtbTsNCiAgYmFja2dyb3VuZDogdmFyKC0tYmctY292ZXIpOw0KICBkaXNwbGF5OiBmbGV4Ow0KICBmbGV4LWRpcmVjdGlvbjogY29sdW1uOw0KICBqdXN0aWZ5LWNvbnRlbnQ6IHNwYWNlLWJldHdlZW47DQogIHBhZ2UtYnJlYWstYWZ0ZXI6IGFsd2F5czsNCiAgYnJlYWstYWZ0ZXI6IHBhZ2U7DQogIGJvcmRlci1ib3R0b206IDRweCBzb2xpZCB2YXIoLS1hY2NlbnQpOw0KfQ0KDQpbZGF0YS10aGVtZT0ibWlkbmlnaHRfY29zbW9zIl0gLmNvdmVyLXBhZ2UsDQpbZGF0YS10aGVtZT0ibWlkbmlnaHRfY29zbW9zIl0gLmNvdmVyLXBhZ2UgaDEsDQpbZGF0YS10aGVtZT0ibWlkbmlnaHRfY29zbW9zIl0gLmNvdmVyLXBhZ2UgLmNvdmVyLXN1YnRpdGxlLA0KW2RhdGEtdGhlbWU9Im1pZG5pZ2h0X2Nvc21vcyJdIC5jb3Zlci1wYWdlIC5jb3Zlci1tZXRhLXZhbHVlIHsNCiAgY29sb3I6ICNmN2Y4ZmM7DQp9DQoNCltkYXRhLXRoZW1lPSJtaWRuaWdodF9jb3Ntb3MiXSAuY292ZXItcGFnZSAuY292ZXItYnJhbmQsDQpbZGF0YS10aGVtZT0ibWlkbmlnaHRfY29zbW9zIl0gLmNvdmVyLXBhZ2UgLmNvdmVyLW1ldGEtbGFiZWwsDQpbZGF0YS10aGVtZT0ibWlkbmlnaHRfY29zbW9zIl0gLmNvdmVyLXBhZ2UgLmNvdmVyLXRhZ2xpbmUgew0KICBjb2xvcjogI2I4YzZlMzsNCn0NCg0KW2RhdGEtdGhlbWU9Im1pZG5pZ2h0X2Nvc21vcyJdIC5jb3Zlci1wYWdlIC5jb3Zlci1jYXJkIHsNCiAgYmFja2dyb3VuZDogcmdiYSgyNTUsIDI1NSwgMjU1LCAwLjA4KTsNCiAgYm9yZGVyLWNvbG9yOiByZ2JhKDI1NSwgMjU1LCAyNTUsIDAuMik7DQp9DQoNCi5jb3Zlci1icmFuZCB7DQogIGZvbnQtc2l6ZTogMTBwdDsNCiAgbGV0dGVyLXNwYWNpbmc6IDAuMTRlbTsNCiAgdGV4dC10cmFuc2Zvcm06IHVwcGVyY2FzZTsNCiAgY29sb3I6IHZhcigtLWFjY2VudC1zdHJvbmcpOw0KICBmb250LXdlaWdodDogNzAwOw0KfQ0KDQouY292ZXItdGFnbGluZSB7DQogIGZvbnQtc2l6ZTogOS41cHQ7DQogIGNvbG9yOiB2YXIoLS10ZXh0LW11dGVkKTsNCiAgbWFyZ2luLXRvcDogNHB4Ow0KfQ0KDQouY292ZXItaGVybyB7DQogIG1hcmdpbjogMjRtbSAwIDE0bW0gMDsNCn0NCg0KLmNvdmVyLWtpY2tlciB7DQogIGRpc3BsYXk6IGlubGluZS1ibG9jazsNCiAgcGFkZGluZzogNHB4IDEycHg7DQogIGJvcmRlci1yYWRpdXM6IDk5OXB4Ow0KICBiYWNrZ3JvdW5kOiB2YXIoLS1iYWRnZS1iZyk7DQogIGNvbG9yOiB2YXIoLS1hY2NlbnQtc3Ryb25nKTsNCiAgZm9udC1zaXplOiA4LjVwdDsNCiAgZm9udC13ZWlnaHQ6IDYwMDsNCiAgbGV0dGVyLXNwYWNpbmc6IDAuMDZlbTsNCiAgdGV4dC10cmFuc2Zvcm06IHVwcGVyY2FzZTsNCiAgbWFyZ2luLWJvdHRvbTogMTRweDsNCn0NCg0KLmNvdmVyLXRpdGxlIHsNCiAgZm9udC1zaXplOiAyOHB0Ow0KICBsaW5lLWhlaWdodDogMS4xODsNCiAgbWFyZ2luLWJvdHRvbTogMTBweDsNCn0NCg0KLmNvdmVyLWNsaWVudC1uYW1lIHsNCiAgZm9udC1zaXplOiAyMHB0Ow0KICBjb2xvcjogdmFyKC0tYWNjZW50KTsNCiAgZm9udC1mYW1pbHk6IEdlb3JnaWEsICJQVCBTZXJpZiIsICJUaW1lcyBOZXcgUm9tYW4iLCBzZXJpZjsNCiAgbWFyZ2luLWJvdHRvbTogMTRweDsNCn0NCg0KLmNvdmVyLXN1YnRpdGxlIHsNCiAgZm9udC1zaXplOiAxMS41cHQ7DQogIGNvbG9yOiB2YXIoLS10ZXh0LW11dGVkKTsNCiAgbWF4LXdpZHRoOiAxNDBtbTsNCn0NCg0KLmNvdmVyLWNhcmQgew0KICBiYWNrZ3JvdW5kOiB2YXIoLS1iZy1wYWdlKTsNCiAgYm9yZGVyOiAxcHggc29saWQgdmFyKC0tYm9yZGVyKTsNCiAgYm9yZGVyLXJhZGl1czogMTBweDsNCiAgcGFkZGluZzogMTZweCAyMHB4Ow0KfQ0KDQouY292ZXItbWV0YS1ncmlkIHsNCiAgZGlzcGxheTogZ3JpZDsNCiAgZ3JpZC10ZW1wbGF0ZS1jb2x1bW5zOiByZXBlYXQoMiwgMWZyKTsNCiAgZ2FwOiAxMnB4IDIwcHg7DQp9DQoNCi5jb3Zlci1tZXRhLWxhYmVsIHsNCiAgZm9udC1zaXplOiA4cHQ7DQogIHRleHQtdHJhbnNmb3JtOiB1cHBlcmNhc2U7DQogIGxldHRlci1zcGFjaW5nOiAwLjA2ZW07DQogIGNvbG9yOiB2YXIoLS10ZXh0LW11dGVkKTsNCn0NCg0KLmNvdmVyLW1ldGEtdmFsdWUgew0KICBmb250LXNpemU6IDEwLjVwdDsNCiAgZm9udC13ZWlnaHQ6IDYwMDsNCiAgbWFyZ2luLXRvcDogMnB4Ow0KfQ0KDQouY292ZXItZm9vdGVyIHsNCiAgZm9udC1zaXplOiA4LjVwdDsNCiAgY29sb3I6IHZhcigtLXRleHQtbXV0ZWQpOw0KICBkaXNwbGF5OiBmbGV4Ow0KICBqdXN0aWZ5LWNvbnRlbnQ6IHNwYWNlLWJldHdlZW47DQogIGJvcmRlci10b3A6IDFweCBzb2xpZCB2YXIoLS1ib3JkZXIpOw0KICBwYWRkaW5nLXRvcDogMTBweDsNCn0NCg0KLyogTWFpbiBDb250ZW50ICovDQouY29udGVudC13cmFwIHsNCiAgcGFkZGluZzogMDsNCn0NCg0KLmFjY3VyYWN5LWJhbm5lciB7DQogIGJhY2tncm91bmQ6IHZhcigtLWJnLXRpbnQpOw0KICBib3JkZXItbGVmdDogNHB4IHNvbGlkIHZhcigtLWFjY2VudCk7DQogIHBhZGRpbmc6IDEwcHggMTRweDsNCiAgYm9yZGVyLXJhZGl1czogMCA2cHggNnB4IDA7DQogIGZvbnQtc2l6ZTogOS4ycHQ7DQogIG1hcmdpbi1ib3R0b206IDE2cHg7DQp9DQoNCi8qIFF1aWNrIFN1bW1hcnkgKi8NCi5zdW1tYXJ5LWJveCB7DQogIGJhY2tncm91bmQ6IHZhcigtLWJnLWNhcmQpOw0KICBib3JkZXI6IDFweCBzb2xpZCB2YXIoLS1ib3JkZXIpOw0KICBib3JkZXItcmFkaXVzOiAxMHB4Ow0KICBwYWRkaW5nOiAxNnB4IDE4cHg7DQogIG1hcmdpbi1ib3R0b206IDE4cHg7DQogIGJyZWFrLWluc2lkZTogYXZvaWQ7DQp9DQoNCi5zZWN0aW9uLWV5ZWJyb3cgew0KICBmb250LXNpemU6IDhwdDsNCiAgdGV4dC10cmFuc2Zvcm06IHVwcGVyY2FzZTsNCiAgbGV0dGVyLXNwYWNpbmc6IDAuMTJlbTsNCiAgY29sb3I6IHZhcigtLWFjY2VudC1zdHJvbmcpOw0KICBmb250LXdlaWdodDogNzAwOw0KICBtYXJnaW4tYm90dG9tOiA0cHg7DQp9DQoNCi5zdW1tYXJ5LWhlYWRsaW5lIHsNCiAgZm9udC1zaXplOiAxNXB0Ow0KICBtYXJnaW4tYm90dG9tOiAxMnB4Ow0KfQ0KDQouc3VtbWFyeS1jYXJkcyB7DQogIGRpc3BsYXk6IGdyaWQ7DQogIGdyaWQtdGVtcGxhdGUtY29sdW1uczogcmVwZWF0KDMsIDFmcik7DQogIGdhcDogMTBweDsNCiAgbWFyZ2luLWJvdHRvbTogMTJweDsNCn0NCg0KLm1pbmktY2FyZCB7DQogIGJhY2tncm91bmQ6IHZhcigtLWJnLXBhZ2UpOw0KICBib3JkZXI6IDFweCBzb2xpZCB2YXIoLS1ib3JkZXIpOw0KICBib3JkZXItcmFkaXVzOiA4cHg7DQogIHBhZGRpbmc6IDEwcHggMTJweDsNCn0NCg0KLm1pbmktY2FyZC10aXRsZSB7DQogIGZvbnQtc2l6ZTogOC4ycHQ7DQogIGZvbnQtd2VpZ2h0OiA3MDA7DQogIHRleHQtdHJhbnNmb3JtOiB1cHBlcmNhc2U7DQogIGNvbG9yOiB2YXIoLS1hY2NlbnQtc3Ryb25nKTsNCiAgbWFyZ2luLWJvdHRvbTogNHB4Ow0KfQ0KDQoubWluaS1jYXJkIHAgew0KICBtYXJnaW46IDA7DQogIGZvbnQtc2l6ZTogOXB0Ow0KICBsaW5lLWhlaWdodDogMS40MjsNCn0NCg0KLmJ1bGxldC1saXN0IHsNCiAgbWFyZ2luOiA4cHggMCAwIDA7DQogIHBhZGRpbmctbGVmdDogMThweDsNCn0NCg0KLmJ1bGxldC1saXN0IGxpIHsNCiAgbWFyZ2luLWJvdHRvbTogNXB4Ow0KfQ0KDQovKiBQYXNzcG9ydDogU1ZHIENoYXJ0cyAmIFRhYmxlcyAqLw0KLmNoYXJ0cy1zZWN0aW9uIHsNCiAgbWFyZ2luLWJvdHRvbTogMjBweDsNCiAgLyogVGhlIHBhc3Nwb3J0IChoZWFkaW5nLCBwYW5jaGFuZ2EsIEQxL0Q5KSBmaXRzIG9uZSBwYWdlOyBzdGFydGluZyBpdCBmcmVzaCBrZWVwcyB0aGUgaGVhZGluZyB3aXRoIHRoZSBjaGFydHMuICovDQogIGJyZWFrLWJlZm9yZTogcGFnZTsNCiAgcGFnZS1icmVhay1iZWZvcmU6IGFsd2F5czsNCiAgcGFnZS1icmVhay1hZnRlcjogYWx3YXlzOw0KICBicmVhay1hZnRlcjogcGFnZTsNCn0NCg0KLmNoYXJ0cy1ncmlkIHsNCiAgZGlzcGxheTogZ3JpZDsNCiAgZ3JpZC10ZW1wbGF0ZS1jb2x1bW5zOiByZXBlYXQoMiwgMWZyKTsNCiAgZ2FwOiAxNHB4Ow0KICBtYXJnaW4tYm90dG9tOiAxNnB4Ow0KICBicmVhay1pbnNpZGU6IGF2b2lkOw0KfQ0KDQouY2hhcnQtYm94IHsNCiAgYm9yZGVyOiAxcHggc29saWQgdmFyKC0tYm9yZGVyKTsNCiAgYm9yZGVyLXJhZGl1czogMTBweDsNCiAgcGFkZGluZzogMTBweCAxMnB4IDEycHggMTJweDsNCiAgYmFja2dyb3VuZDogdmFyKC0tYmctY2FyZCk7DQogIHRleHQtYWxpZ246IGNlbnRlcjsNCiAgYnJlYWstaW5zaWRlOiBhdm9pZDsNCn0NCg0KLmNoYXJ0LWJveC10aXRsZSB7DQogIGZvbnQtc2l6ZTogMTAuNXB0Ow0KICBmb250LXdlaWdodDogNzAwOw0KICBtYXJnaW4tYm90dG9tOiAycHg7DQp9DQoNCi5jaGFydC1ib3gtc3VidGl0bGUgew0KICBmb250LXNpemU6IDguM3B0Ow0KICBjb2xvcjogdmFyKC0tdGV4dC1tdXRlZCk7DQogIG1hcmdpbi1ib3R0b206IDhweDsNCn0NCg0KLmNoYXJ0LXN2ZyB7DQogIHdpZHRoOiAxMDAlOw0KICBtYXgtd2lkdGg6IDI2NXB4Ow0KICBoZWlnaHQ6IGF1dG87DQogIGRpc3BsYXk6IGJsb2NrOw0KICBtYXJnaW46IDAgYXV0bzsNCn0NCg0KLmNoYXJ0cy1zZWN0aW9uIGgyLA0KLnBhbmNoYW5nYS1iYXIgew0KICBicmVhay1hZnRlcjogYXZvaWQ7DQogIHBhZ2UtYnJlYWstYWZ0ZXI6IGF2b2lkOw0KfQ0KDQoucGFuY2hhbmdhLWJhciB7DQogIGRpc3BsYXk6IGdyaWQ7DQogIGdyaWQtdGVtcGxhdGUtY29sdW1uczogcmVwZWF0KDUsIDFmcik7DQogIGdhcDogOHB4Ow0KICBtYXJnaW4tYm90dG9tOiAxNHB4Ow0KICBicmVhay1pbnNpZGU6IGF2b2lkOw0KfQ0KDQoucGFuY2hhbmdhLWNlbGwgew0KICBiYWNrZ3JvdW5kOiB2YXIoLS1iZy1jYXJkKTsNCiAgYm9yZGVyOiAxcHggc29saWQgdmFyKC0tYm9yZGVyKTsNCiAgYm9yZGVyLXJhZGl1czogNnB4Ow0KICBwYWRkaW5nOiA3cHggOXB4Ow0KfQ0KDQoucGFuY2hhbmdhLWxhYmVsIHsNCiAgZm9udC1zaXplOiA3LjVwdDsNCiAgdGV4dC10cmFuc2Zvcm06IHVwcGVyY2FzZTsNCiAgY29sb3I6IHZhcigtLXRleHQtbXV0ZWQpOw0KfQ0KDQoucGFuY2hhbmdhLXZhbCB7DQogIGZvbnQtc2l6ZTogOXB0Ow0KICBmb250LXdlaWdodDogNjAwOw0KICBtYXJnaW4tdG9wOiAycHg7DQp9DQoNCi8qIFRhYmxlcyAqLw0KdGFibGUuZGF0YS10YWJsZSB7DQogIHdpZHRoOiAxMDAlOw0KICBib3JkZXItY29sbGFwc2U6IGNvbGxhcHNlOw0KICBmb250LXNpemU6IDguN3B0Ow0KICBtYXJnaW4tYm90dG9tOiAxNHB4Ow0KICBicmVhay1pbnNpZGU6IGF2b2lkOw0KfQ0KDQp0YWJsZS5kYXRhLXRhYmxlIHRoIHsNCiAgYmFja2dyb3VuZDogdmFyKC0tYmctdGludCk7DQogIGNvbG9yOiB2YXIoLS10ZXh0LW1haW4pOw0KICB0ZXh0LWFsaWduOiBsZWZ0Ow0KICBmb250LXdlaWdodDogNzAwOw0KICBwYWRkaW5nOiA2cHggOHB4Ow0KICBib3JkZXItYm90dG9tOiAycHggc29saWQgdmFyKC0tYWNjZW50KTsNCn0NCg0KdGFibGUuZGF0YS10YWJsZSB0ZCB7DQogIHBhZGRpbmc6IDUuNXB4IDhweDsNCiAgYm9yZGVyLWJvdHRvbTogMXB4IHNvbGlkIHZhcigtLWJvcmRlcik7DQogIHZlcnRpY2FsLWFsaWduOiB0b3A7DQp9DQoNCnRhYmxlLmRhdGEtdGFibGUgdHI6bnRoLWNoaWxkKGV2ZW4pIHRkIHsNCiAgYmFja2dyb3VuZDogI2ZhZmFmYTsNCn0NCg0KLnRhZyB7DQogIGRpc3BsYXk6IGlubGluZS1ibG9jazsNCiAgcGFkZGluZzogMXB4IDZweDsNCiAgYm9yZGVyLXJhZGl1czogNHB4Ow0KICBmb250LXNpemU6IDcuNXB0Ow0KICBmb250LXdlaWdodDogNjAwOw0KICBiYWNrZ3JvdW5kOiB2YXIoLS1iYWRnZS1iZyk7DQogIGNvbG9yOiB2YXIoLS1hY2NlbnQtc3Ryb25nKTsNCn0NCg0KLyogQ2hhcHRlcnMgKi8NCi5jaGFwdGVyIHsNCiAgbWFyZ2luLWJvdHRvbTogMjBweDsNCn0NCg0KLmNoYXB0ZXItaGVhZGVyIHsNCiAgYm9yZGVyLWJvdHRvbTogMnB4IHNvbGlkIHZhcigtLWFjY2VudCk7DQogIHBhZGRpbmctYm90dG9tOiA2cHg7DQogIG1hcmdpbi1ib3R0b206IDEycHg7DQogIGJyZWFrLWluc2lkZTogYXZvaWQ7DQogIHBhZ2UtYnJlYWstaW5zaWRlOiBhdm9pZDsNCiAgYnJlYWstYWZ0ZXI6IGF2b2lkOw0KICBwYWdlLWJyZWFrLWFmdGVyOiBhdm9pZDsNCn0NCg0KLmNoYXB0ZXItbnVtIHsNCiAgZm9udC1zaXplOiA4LjVwdDsNCiAgdGV4dC10cmFuc2Zvcm06IHVwcGVyY2FzZTsNCiAgbGV0dGVyLXNwYWNpbmc6IDAuMTRlbTsNCiAgY29sb3I6IHZhcigtLWFjY2VudCk7DQogIGZvbnQtd2VpZ2h0OiA3MDA7DQp9DQoNCi5jaGFwdGVyLXRpdGxlIHsNCiAgZm9udC1zaXplOiAxNnB0Ow0KICBtYXJnaW46IDJweCAwIDAgMDsNCn0NCg0KLmNoYXB0ZXItbGVhZCB7DQogIGZvbnQtc2l6ZTogMTAuMnB0Ow0KICBjb2xvcjogdmFyKC0tdGV4dC1tdXRlZCk7DQogIGZvbnQtc3R5bGU6IGl0YWxpYzsNCiAgbWFyZ2luOiAwIDAgMTJweCAwOw0KICBicmVhay1hZnRlcjogYXZvaWQ7DQp9DQoNCi50b3BpYy1ibG9jayB7DQogIG1hcmdpbi1ib3R0b206IDE0cHg7DQp9DQoNCi50b3BpYy1oZWFkaW5nIHsNCiAgZm9udC1zaXplOiAxMS44cHQ7DQogIG1hcmdpbjogMCAwIDRweCAwOw0KICBjb2xvcjogdmFyKC0tYWNjZW50LXN0cm9uZyk7DQogIGJyZWFrLWFmdGVyOiBhdm9pZDsNCn0NCg0KLmluZGljYXRvci1waWxsIHsNCiAgZGlzcGxheTogaW5saW5lLWJsb2NrOw0KICBmb250LXNpemU6IDhwdDsNCiAgY29sb3I6IHZhcigtLWFjY2VudC1zdHJvbmcpOw0KICBiYWNrZ3JvdW5kOiB2YXIoLS1iYWRnZS1iZyk7DQogIHBhZGRpbmc6IDJweCA4cHg7DQogIGJvcmRlci1yYWRpdXM6IDRweDsNCiAgbWFyZ2luLWJvdHRvbTogNnB4Ow0KICBmb250LXdlaWdodDogNjAwOw0KICBicmVhay1hZnRlcjogYXZvaWQ7DQp9DQoNCi8qIGJyZWFrLWFmdGVyIGhhcyBubyBlZmZlY3Qgb24gaW5saW5lLWxldmVsIGJveGVzOiByZW5kZXIgdGhlIHBpbGwgYXMgYSBzaHJpbmstdG8tZml0IGJsb2NrIHNvIGl0IHN0YXlzIHdpdGggdGhlIGZpcnN0IHBhcmFncmFwaC4gKi8NCi50b3BpYy1ibG9jayAuaW5kaWNhdG9yLXBpbGwgew0KICBkaXNwbGF5OiB0YWJsZTsNCn0NCg0KLnRvcGljLWhlYWRpbmcsDQouaW5kaWNhdG9yLXBpbGwgew0KICBwYWdlLWJyZWFrLWFmdGVyOiBhdm9pZDsNCn0NCg0KLnRvcGljLWJsb2NrIHAsDQouY2hhcHRlci1sZWFkIHsNCiAgb3JwaGFuczogMzsNCiAgd2lkb3dzOiAzOw0KfQ0KDQoudG9waWMtYmxvY2sgcCB7DQogIG1hcmdpbjogMCAwIDhweCAwOw0KICB0ZXh0LWFsaWduOiBsZWZ0Ow0KfQ0KDQouY2FsbG91dCB7DQogIGJhY2tncm91bmQ6IHZhcigtLWJnLWNhbGxvdXQtYWR2aWNlKTsNCiAgYm9yZGVyLWxlZnQ6IDMuNXB4IHNvbGlkIHZhcigtLWJvcmRlci1jYWxsb3V0LWFkdmljZSk7DQogIHBhZGRpbmc6IDlweCAxMnB4Ow0KICBib3JkZXItcmFkaXVzOiAwIDZweCA2cHggMDsNCiAgbWFyZ2luOiA4cHggMCAxMnB4IDA7DQogIGJyZWFrLWluc2lkZTogYXZvaWQ7DQp9DQoNCi5jYWxsb3V0Lndhcm5pbmcgew0KICBiYWNrZ3JvdW5kOiB2YXIoLS1iZy1jYWxsb3V0LXdhcm4pOw0KICBib3JkZXItbGVmdC1jb2xvcjogdmFyKC0tYm9yZGVyLWNhbGxvdXQtd2Fybik7DQp9DQoNCi5jYWxsb3V0LXRpdGxlIHsNCiAgZm9udC1zaXplOiA4LjhwdDsNCiAgZm9udC13ZWlnaHQ6IDcwMDsNCiAgbWFyZ2luLWJvdHRvbTogM3B4Ow0KfQ0KDQouY2FsbG91dCBwIHsNCiAgbWFyZ2luOiAwOw0KICBmb250LXNpemU6IDkuM3B0Ow0KfQ0KDQovKiA5MC1EYXkgUGxhbiAqLw0KLnBsYW4tZ3JpZCB7DQogIGRpc3BsYXk6IGdyaWQ7DQogIGdyaWQtdGVtcGxhdGUtY29sdW1uczogcmVwZWF0KDMsIDFmcik7DQogIGdhcDogMTBweDsNCiAgbWFyZ2luLWJvdHRvbTogMThweDsNCiAgYnJlYWstaW5zaWRlOiBhdm9pZDsNCn0NCg0KLnBsYW4tY2FyZCB7DQogIGJhY2tncm91bmQ6IHZhcigtLWJnLWNhcmQpOw0KICBib3JkZXI6IDFweCBzb2xpZCB2YXIoLS1ib3JkZXIpOw0KICBib3JkZXItcmFkaXVzOiA4cHg7DQogIHBhZGRpbmc6IDEwcHggMTJweDsNCn0NCg0KLnBsYW4tY2FyZC10aXRsZSB7DQogIGZvbnQtc2l6ZTogOS4ycHQ7DQogIGZvbnQtd2VpZ2h0OiA3MDA7DQogIGNvbG9yOiB2YXIoLS1hY2NlbnQtc3Ryb25nKTsNCiAgbWFyZ2luLWJvdHRvbTogNnB4Ow0KfQ0KDQoucGxhbi1jYXJkIHVsIHsNCiAgbWFyZ2luOiAwOw0KICBwYWRkaW5nLWxlZnQ6IDE2cHg7DQogIGZvbnQtc2l6ZTogOC44cHQ7DQp9DQoNCi5wbGFuLWNhcmQgbGkgew0KICBtYXJnaW4tYm90dG9tOiA0cHg7DQp9DQoNCi8qIEdsb3NzYXJ5LCBVcHNlbGwgJiBEaXNjbGFpbWVyICovDQouZ2xvc3NhcnktZ3JpZCB7DQogIGRpc3BsYXk6IGdyaWQ7DQogIGdyaWQtdGVtcGxhdGUtY29sdW1uczogcmVwZWF0KDIsIDFmcik7DQogIGdhcDogOHB4IDE0cHg7DQogIG1hcmdpbi1ib3R0b206IDE2cHg7DQp9DQoNCi5nbG9zc2FyeS1pdGVtIHsNCiAgYm9yZGVyLWJvdHRvbTogMXB4IHNvbGlkIHZhcigtLWJvcmRlcik7DQogIHBhZGRpbmctYm90dG9tOiA1cHg7DQogIGZvbnQtc2l6ZTogOC44cHQ7DQogIGJyZWFrLWluc2lkZTogYXZvaWQ7DQp9DQoNCi5nbG9zc2FyeS10ZXJtIHsNCiAgZm9udC13ZWlnaHQ6IDcwMDsNCiAgY29sb3I6IHZhcigtLWFjY2VudC1zdHJvbmcpOw0KfQ0KDQoudXBzZWxsLWJveCB7DQogIGJhY2tncm91bmQ6IHZhcigtLWJnLXRpbnQpOw0KICBib3JkZXI6IDFweCBzb2xpZCB2YXIoLS1ib3JkZXIpOw0KICBib3JkZXItcmFkaXVzOiAxMHB4Ow0KICBwYWRkaW5nOiAxNHB4IDE4cHg7DQogIG1hcmdpbi1ib3R0b206IDE0cHg7DQogIGJyZWFrLWluc2lkZTogYXZvaWQ7DQp9DQoNCi51cHNlbGwtb3B0aW9ucyB7DQogIGRpc3BsYXk6IGdyaWQ7DQogIGdyaWQtdGVtcGxhdGUtY29sdW1uczogcmVwZWF0KDMsIDFmcik7DQogIGdhcDogMTBweDsNCiAgbWFyZ2luOiAxMHB4IDA7DQp9DQoNCi51cHNlbGwtaXRlbSB7DQogIGJhY2tncm91bmQ6IHZhcigtLWJnLXBhZ2UpOw0KICBib3JkZXI6IDFweCBzb2xpZCB2YXIoLS1ib3JkZXIpOw0KICBib3JkZXItcmFkaXVzOiA2cHg7DQogIHBhZGRpbmc6IDlweCAxMHB4Ow0KICBmb250LXNpemU6IDguNnB0Ow0KfQ0KDQoudXBzZWxsLWl0ZW0gc3Ryb25nIHsNCiAgZGlzcGxheTogYmxvY2s7DQogIGNvbG9yOiB2YXIoLS1hY2NlbnQtc3Ryb25nKTsNCiAgbWFyZ2luLWJvdHRvbTogM3B4Ow0KfQ0KDQouZGlzY2xhaW1lci1ib3ggew0KICBib3JkZXItdG9wOiAxcHggc29saWQgdmFyKC0tYm9yZGVyKTsNCiAgcGFkZGluZy10b3A6IDEwcHg7DQogIGZvbnQtc2l6ZTogOC4ycHQ7DQogIGNvbG9yOiB2YXIoLS10ZXh0LW11dGVkKTsNCiAgYnJlYWstaW5zaWRlOiBhdm9pZDsNCn0NCg0KLyogPT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT0NCiAgIEluZm9ncmFwaGljIERhc2hib2FyZCBXaWRnZXRzIChBc2h0YWthdmFyZ2EsIFNoYWRiYWxhLCBEYXNoYSwgRWxlbWVudHMpDQogICA9PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PSAqLw0KDQouaW5mb2dyYXBoaWMtcGFnZSB7DQogIG1hcmdpbi1ib3R0b206IDE4cHg7DQogIHBhZ2UtYnJlYWstYWZ0ZXI6IGFsd2F5czsNCiAgYnJlYWstYWZ0ZXI6IHBhZ2U7DQp9DQoNCi5pbmZvZ3JhcGhpYy1jYXJkIHsNCiAgYmFja2dyb3VuZDogdmFyKC0tYmctcGFnZSk7DQogIGJvcmRlcjogMXB4IHNvbGlkIHZhcigtLWJvcmRlcik7DQogIGJvcmRlci1yYWRpdXM6IDEwcHg7DQogIHBhZGRpbmc6IDEycHggMTRweDsNCiAgbWFyZ2luLWJvdHRvbTogMTJweDsNCiAgYnJlYWstaW5zaWRlOiBhdm9pZDsNCn0NCg0KLmluZm9ncmFwaGljLWNhcmQtaGVhZCB7DQogIGRpc3BsYXk6IGZsZXg7DQogIGp1c3RpZnktY29udGVudDogc3BhY2UtYmV0d2VlbjsNCiAgYWxpZ24taXRlbXM6IGJhc2VsaW5lOw0KICBtYXJnaW4tYm90dG9tOiA4cHg7DQp9DQoNCi5pbmZvZ3JhcGhpYy1jYXJkLXRpdGxlIHsNCiAgZm9udC1mYW1pbHk6IEdlb3JnaWEsICJQVCBTZXJpZiIsICJUaW1lcyBOZXcgUm9tYW4iLCBzZXJpZjsNCiAgZm9udC1zaXplOiAxMS41cHQ7DQogIGZvbnQtd2VpZ2h0OiA3MDA7DQogIGNvbG9yOiB2YXIoLS10ZXh0LW1haW4pOw0KICBtYXJnaW46IDA7DQp9DQoNCi5pbmZvZ3JhcGhpYy1jYXJkLW1ldGEgew0KICBmb250LXNpemU6IDhwdDsNCiAgY29sb3I6IHZhcigtLXRleHQtbXV0ZWQpOw0KfQ0KDQouaW5mb2dyYXBoaWMtZHVvIHsNCiAgZGlzcGxheTogZ3JpZDsNCiAgZ3JpZC10ZW1wbGF0ZS1jb2x1bW5zOiAxZnIgMWZyOw0KICBnYXA6IDEycHg7DQogIG1hcmdpbi1ib3R0b206IDEycHg7DQogIGJyZWFrLWluc2lkZTogYXZvaWQ7DQp9DQoNCi8qIEFzaHRha2F2YXJnYSBIZWF0bWFwICovDQouYXYtdGFibGUgew0KICB3aWR0aDogMTAwJTsNCiAgYm9yZGVyLWNvbGxhcHNlOiBjb2xsYXBzZTsNCiAgZm9udC1zaXplOiA4LjRwdDsNCn0NCg0KLmF2LXRhYmxlIHRoIHsNCiAgdGV4dC1hbGlnbjogbGVmdDsNCiAgZm9udC1zaXplOiA3LjRwdDsNCiAgdGV4dC10cmFuc2Zvcm06IHVwcGVyY2FzZTsNCiAgbGV0dGVyLXNwYWNpbmc6IDAuMDZlbTsNCiAgY29sb3I6IHZhcigtLXRleHQtbXV0ZWQpOw0KICBwYWRkaW5nOiAzcHggNnB4IDVweCA2cHg7DQogIGJvcmRlci1ib3R0b206IDFweCBzb2xpZCB2YXIoLS1ib3JkZXIpOw0KfQ0KDQouYXYtdGFibGUgdGg6bGFzdC1jaGlsZCB7DQogIHRleHQtYWxpZ246IGNlbnRlcjsNCiAgd2lkdGg6IDQ0JTsNCn0NCg0KLmF2LXRhYmxlIHRkIHsNCiAgcGFkZGluZzogMi41cHggNnB4Ow0KICBib3JkZXItYm90dG9tOiAxcHggc29saWQgI2YwZWNlNTsNCn0NCg0KLmF2LXNpZ24tY2VsbCB7DQogIGRpc3BsYXk6IGZsZXg7DQogIGFsaWduLWl0ZW1zOiBjZW50ZXI7DQogIGp1c3RpZnktY29udGVudDogc3BhY2UtYmV0d2VlbjsNCn0NCg0KLmF2LWhvdXNlLW11dGVkIHsNCiAgZm9udC1zaXplOiA3LjZwdDsNCiAgY29sb3I6IHZhcigtLXRleHQtbXV0ZWQpOw0KfQ0KDQouYXYtaGVhdC1jZWxsIHsNCiAgdGV4dC1hbGlnbjogY2VudGVyOw0KICBmb250LXdlaWdodDogNzAwOw0KICBib3JkZXItcmFkaXVzOiA0cHg7DQogIHBhZGRpbmc6IDNweCA4cHg7DQogIGNvbG9yOiAjMWYyNDJiOw0KICAtd2Via2l0LXByaW50LWNvbG9yLWFkanVzdDogZXhhY3Q7DQogIHByaW50LWNvbG9yLWFkanVzdDogZXhhY3Q7DQp9DQoNCi5hdi10b3RhbC1yb3cgdGQgew0KICBmb250LXdlaWdodDogNzAwOw0KICBib3JkZXItdG9wOiAxLjVweCBzb2xpZCB2YXIoLS1ib3JkZXIpOw0KICBib3JkZXItYm90dG9tOiBub25lOw0KICBwYWRkaW5nLXRvcDogNXB4Ow0KfQ0KDQovKiBTaGFkYmFsYSA2LWNvbXBvbmVudCBTdGFja2VkIEJhcnMgKi8NCi5zaGFkYmFsYS1saXN0IHsNCiAgZGlzcGxheTogZmxleDsNCiAgZmxleC1kaXJlY3Rpb246IGNvbHVtbjsNCiAgZ2FwOiA2cHg7DQp9DQoNCi5zYi1yb3cgew0KICBkaXNwbGF5OiBncmlkOw0KICBncmlkLXRlbXBsYXRlLWNvbHVtbnM6IDk2cHggMWZyIDExMnB4Ow0KICBhbGlnbi1pdGVtczogY2VudGVyOw0KICBnYXA6IDhweDsNCiAgZm9udC1zaXplOiA4LjRwdDsNCn0NCg0KLnNiLXBsYW5ldCB7DQogIGZvbnQtd2VpZ2h0OiA2MDA7DQogIHdoaXRlLXNwYWNlOiBub3dyYXA7DQp9DQoNCi5zYi1yYW5rIHsNCiAgY29sb3I6IHZhcigtLWFjY2VudC1zdHJvbmcpOw0KICBmb250LXNpemU6IDcuOHB0Ow0KICBmb250LXdlaWdodDogNzAwOw0KfQ0KDQouc2ItdHJhY2sgew0KICBiYWNrZ3JvdW5kOiAjZjFmM2Y1Ow0KICBib3JkZXItcmFkaXVzOiA5OTlweDsNCiAgaGVpZ2h0OiA5cHg7DQogIG92ZXJmbG93OiBoaWRkZW47DQogIGRpc3BsYXk6IGZsZXg7DQogIC13ZWJraXQtcHJpbnQtY29sb3ItYWRqdXN0OiBleGFjdDsNCiAgcHJpbnQtY29sb3ItYWRqdXN0OiBleGFjdDsNCn0NCg0KLnNiLWJhciB7DQogIGhlaWdodDogMTAwJTsNCiAgLXdlYmtpdC1wcmludC1jb2xvci1hZGp1c3Q6IGV4YWN0Ow0KICBwcmludC1jb2xvci1hZGp1c3Q6IGV4YWN0Ow0KfQ0KDQouc2Itc2VnLXN0aGFuYSB7IGJhY2tncm91bmQ6ICMxZDdmZDM7IH0NCi5zYi1zZWctZGlnIHsgYmFja2dyb3VuZDogIzFmOWQ1NTsgfQ0KLnNiLXNlZy1rYWxhIHsgYmFja2dyb3VuZDogI2VhNTgwYzsgfQ0KLnNiLXNlZy1jaGVzdGEgeyBiYWNrZ3JvdW5kOiAjMWYyOTM3OyB9DQouc2Itc2VnLW5haXNhcmdpa2EgeyBiYWNrZ3JvdW5kOiAjNjQ3NDhiOyB9DQouc2Itc2VnLWRyaWsgeyBiYWNrZ3JvdW5kOiAjZGMyNjI2OyB9DQoNCi5zYi1zY29yZSB7DQogIGRpc3BsYXk6IGZsZXg7DQogIGFsaWduLWl0ZW1zOiBjZW50ZXI7DQogIGp1c3RpZnktY29udGVudDogZmxleC1lbmQ7DQogIGdhcDogNXB4Ow0KICBmb250LXNpemU6IDcuOHB0Ow0KICB3aGl0ZS1zcGFjZTogbm93cmFwOw0KfQ0KDQouc3RhdHVzLXBpbGwgew0KICBkaXNwbGF5OiBpbmxpbmUtYmxvY2s7DQogIHBhZGRpbmc6IDFweCA2cHg7DQogIGJvcmRlci1yYWRpdXM6IDRweDsNCiAgZm9udC1zaXplOiA3LjJwdDsNCiAgZm9udC13ZWlnaHQ6IDcwMDsNCiAgLXdlYmtpdC1wcmludC1jb2xvci1hZGp1c3Q6IGV4YWN0Ow0KICBwcmludC1jb2xvci1hZGp1c3Q6IGV4YWN0Ow0KfQ0KDQouc3RhdHVzLXN0cm9uZyB7IGJhY2tncm91bmQ6ICNkY2ZjZTc7IGNvbG9yOiAjMTY2NTM0OyB9DQouc3RhdHVzLWFkZXF1YXRlIHsgYmFja2dyb3VuZDogI2U4ZjVlZTsgY29sb3I6ICMxZTZiNDM7IH0NCi5zdGF0dXMtbG93IHsgYmFja2dyb3VuZDogI2ZlZjNjNzsgY29sb3I6ICM5MjQwMGU7IH0NCi5zdGF0dXMtYWJzZW50IHsgYmFja2dyb3VuZDogI2RjZmNlNzsgY29sb3I6ICMxNjY1MzQ7IH0NCi5zdGF0dXMtY2FuY2VsbGVkIHsgYmFja2dyb3VuZDogI2UwZjJmZTsgY29sb3I6ICMwNzU5ODU7IH0NCi5zdGF0dXMtcHJlc2VudCB7IGJhY2tncm91bmQ6ICNmZWUyZTI7IGNvbG9yOiAjOTkxYjFiOyB9DQoNCi5zYi1sZWdlbmQgew0KICBkaXNwbGF5OiBmbGV4Ow0KICBmbGV4LXdyYXA6IHdyYXA7DQogIGdhcDogMTBweDsNCiAgbWFyZ2luLXRvcDogOHB4Ow0KICBmb250LXNpemU6IDcuNXB0Ow0KICBjb2xvcjogdmFyKC0tdGV4dC1tdXRlZCk7DQp9DQoNCi5zYi1sZWdlbmQtaXRlbSB7DQogIGRpc3BsYXk6IGlubGluZS1mbGV4Ow0KICBhbGlnbi1pdGVtczogY2VudGVyOw0KICBnYXA6IDRweDsNCn0NCg0KLnNiLWRvdCB7DQogIHdpZHRoOiA3cHg7DQogIGhlaWdodDogN3B4Ow0KICBib3JkZXItcmFkaXVzOiA1MCU7DQogIGRpc3BsYXk6IGlubGluZS1ibG9jazsNCiAgLXdlYmtpdC1wcmludC1jb2xvci1hZGp1c3Q6IGV4YWN0Ow0KICBwcmludC1jb2xvci1hZGp1c3Q6IGV4YWN0Ow0KfQ0KDQovKiBWaW1zaG90dGFyaSBEYXNoYSBIb3Jpem9udGFsIFRpbWVsaW5lICovDQouZGFzaGEtYmFsYW5jZS1ub3RlIHsNCiAgZm9udC1zaXplOiA4LjRwdDsNCiAgY29sb3I6IHZhcigtLXRleHQtbXV0ZWQpOw0KICBib3JkZXItbGVmdDogMi41cHggc29saWQgdmFyKC0tYm9yZGVyKTsNCiAgcGFkZGluZy1sZWZ0OiA4cHg7DQogIG1hcmdpbi1ib3R0b206IDhweDsNCn0NCg0KLmRhc2hhLXRpbWVsaW5lIHsNCiAgZGlzcGxheTogZmxleDsNCiAgZmxleC1kaXJlY3Rpb246IGNvbHVtbjsNCiAgZ2FwOiA1cHg7DQp9DQoNCi5kdC1yb3cgew0KICBkaXNwbGF5OiBncmlkOw0KICBncmlkLXRlbXBsYXRlLWNvbHVtbnM6IDc4cHggMWZyIDc4cHg7DQogIGFsaWduLWl0ZW1zOiBjZW50ZXI7DQogIGdhcDogMTBweDsNCiAgZm9udC1zaXplOiA4LjRwdDsNCn0NCg0KLmR0LWxvcmQgew0KICBmb250LXdlaWdodDogNjAwOw0KICBjb2xvcjogdmFyKC0tdGV4dC1tYWluKTsNCn0NCg0KLmR0LXJvdy5hY3RpdmUgLmR0LWxvcmQgew0KICBjb2xvcjogdmFyKC0tYWNjZW50LXN0cm9uZyk7DQogIGZvbnQtd2VpZ2h0OiA3MDA7DQp9DQoNCi5kdC10cmFjayB7DQogIGJhY2tncm91bmQ6ICNlZGVkZWQ7DQogIGJvcmRlci1yYWRpdXM6IDk5OXB4Ow0KICBoZWlnaHQ6IDlweDsNCiAgb3ZlcmZsb3c6IGhpZGRlbjsNCiAgLXdlYmtpdC1wcmludC1jb2xvci1hZGp1c3Q6IGV4YWN0Ow0KICBwcmludC1jb2xvci1hZGp1c3Q6IGV4YWN0Ow0KfQ0KDQouZHQtZmlsbCB7DQogIGhlaWdodDogMTAwJTsNCiAgYm9yZGVyLXJhZGl1czogOTk5cHg7DQogIGJhY2tncm91bmQ6ICM4YThmOTg7DQogIC13ZWJraXQtcHJpbnQtY29sb3ItYWRqdXN0OiBleGFjdDsNCiAgcHJpbnQtY29sb3ItYWRqdXN0OiBleGFjdDsNCn0NCg0KLmR0LXJvdy5hY3RpdmUgLmR0LWZpbGwgew0KICBiYWNrZ3JvdW5kOiB2YXIoLS1hY2NlbnQpOw0KfQ0KDQouZHQtZGF0ZXMgew0KICB0ZXh0LWFsaWduOiByaWdodDsNCiAgZm9udC1zaXplOiA3LjhwdDsNCiAgY29sb3I6IHZhcigtLXRleHQtbXV0ZWQpOw0KICBmb250LXZhcmlhbnQtbnVtZXJpYzogdGFidWxhci1udW1zOw0KfQ0KDQovKiBFbGVtZW50cyBEb251dCAmIFRyYW5zaXRzIC8gRG9zaGFzICovDQouZWxlbWVudHMtd3JhcCB7DQogIGRpc3BsYXk6IGdyaWQ7DQogIGdyaWQtdGVtcGxhdGUtY29sdW1uczogMTA0cHggMWZyOw0KICBhbGlnbi1pdGVtczogY2VudGVyOw0KICBnYXA6IDEycHg7DQp9DQoNCi5lbC1iYXJzIHsNCiAgZGlzcGxheTogZmxleDsNCiAgZmxleC1kaXJlY3Rpb246IGNvbHVtbjsNCiAgZ2FwOiA2cHg7DQp9DQoNCi5lbC1yb3cgew0KICBmb250LXNpemU6IDguMnB0Ow0KfQ0KDQouZWwtcm93LXRvcCB7DQogIGRpc3BsYXk6IGZsZXg7DQogIGp1c3RpZnktY29udGVudDogc3BhY2UtYmV0d2VlbjsNCiAgbWFyZ2luLWJvdHRvbTogMnB4Ow0KfQ0KDQouZWwtdHJhY2sgew0KICBoZWlnaHQ6IDZweDsNCiAgYmFja2dyb3VuZDogI2VjZWFlNDsNCiAgYm9yZGVyLXJhZGl1czogOTk5cHg7DQogIG92ZXJmbG93OiBoaWRkZW47DQogIC13ZWJraXQtcHJpbnQtY29sb3ItYWRqdXN0OiBleGFjdDsNCiAgcHJpbnQtY29sb3ItYWRqdXN0OiBleGFjdDsNCn0NCg0KLmVsLWZpbGwgew0KICBoZWlnaHQ6IDEwMCU7DQogIGJvcmRlci1yYWRpdXM6IDk5OXB4Ow0KICAtd2Via2l0LXByaW50LWNvbG9yLWFkanVzdDogZXhhY3Q7DQogIHByaW50LWNvbG9yLWFkanVzdDogZXhhY3Q7DQp9DQoNCi50cmFuc2l0LXBpbGxzIHsNCiAgZGlzcGxheTogZmxleDsNCiAgZmxleC1kaXJlY3Rpb246IGNvbHVtbjsNCiAgZ2FwOiA2cHg7DQogIG1hcmdpbi1ib3R0b206IDhweDsNCn0NCg0KLnRyYW5zaXQtaXRlbSB7DQogIGRpc3BsYXk6IGZsZXg7DQogIGFsaWduLWl0ZW1zOiBjZW50ZXI7DQogIGdhcDogN3B4Ow0KICBmb250LXNpemU6IDguM3B0Ow0KICBwYWRkaW5nOiA1cHggOHB4Ow0KICBib3JkZXI6IDFweCBzb2xpZCB2YXIoLS1ib3JkZXIpOw0KICBib3JkZXItcmFkaXVzOiA2cHg7DQogIGJhY2tncm91bmQ6IHZhcigtLWJnLWNhcmQpOw0KfQ0KDQoucGxhbmV0LXBpbGwgew0KICBkaXNwbGF5OiBpbmxpbmUtYmxvY2s7DQogIGJhY2tncm91bmQ6ICMxODE4MWI7DQogIGNvbG9yOiAjZmZmZmZmOw0KICBmb250LXNpemU6IDcuNHB0Ow0KICBmb250LXdlaWdodDogNzAwOw0KICBwYWRkaW5nOiAycHggN3B4Ow0KICBib3JkZXItcmFkaXVzOiA5OTlweDsNCiAgd2hpdGUtc3BhY2U6IG5vd3JhcDsNCiAgLXdlYmtpdC1wcmludC1jb2xvci1hZGp1c3Q6IGV4YWN0Ow0KICBwcmludC1jb2xvci1hZGp1c3Q6IGV4YWN0Ow0KfQ0KDQouZG9zaGEtcGlsbHMgew0KICBkaXNwbGF5OiBmbGV4Ow0KICBmbGV4LXdyYXA6IHdyYXA7DQogIGdhcDogNnB4Ow0KfQ0KDQouZG9zaGEtY2hpcCB7DQogIGRpc3BsYXk6IGlubGluZS1mbGV4Ow0KICBhbGlnbi1pdGVtczogY2VudGVyOw0KICBnYXA6IDVweDsNCiAgYm9yZGVyOiAxcHggc29saWQgdmFyKC0tYm9yZGVyKTsNCiAgYm9yZGVyLXJhZGl1czogNnB4Ow0KICBwYWRkaW5nOiA0cHggN3B4Ow0KICBmb250LXNpemU6IDcuN3B0Ow0KICBiYWNrZ3JvdW5kOiB2YXIoLS1iZy1wYWdlKTsNCn0NCg=="
EMBEDDED_BRAND_B64 = "ew0KICAiYnJhbmRfbmFtZSI6ICLQkNC60LDQtNC10LzQuNGPINCh0LLQtdGC0LAg0JTQttC50L7RgtC40YgiLA0KICAiYXV0aG9yX3RpdGxlIjogItCf0LXRgNGB0L7QvdCw0LvRjNC90YvQuSDQsNGB0YLRgNC+0LvQvtCz0LjRh9C10YHQutC40Lkg0YDQsNC30LHQvtGAIiwNCiAgInRhZ2xpbmUiOiAi0K/RgdC90LDRjyDQstC10LTQuNGH0LXRgdC60LDRjyDQsNGB0YLRgNC+0LvQvtCz0LjRjyDQtNC70Y8g0L7RgdC+0LfQvdCw0L3QvdGL0YUg0YDQtdGI0LXQvdC40LkiLA0KICAidGhlbWUiOiAiaXZvcnlfZ29sZCIsDQogICJ0b25lX29mX3ZvaWNlIjogIndhcm1fZXhwZXJ0IiwNCiAgImNvbnRhY3Rfd2Vic2l0ZSI6ICJodHRwczovL2p5b3Rpc2gtc3R1ZGlvLmV4YW1wbGUiLA0KICAiY29udGFjdF90ZWxlZ3JhbSI6ICJAanlvdGlzaF9zdHVkaW9fZXhhbXBsZSIsDQogICJjb250YWN0X2VtYWlsIjogImhlbGxvQGp5b3Rpc2gtc3R1ZGlvLmV4YW1wbGUiLA0KICAicmVwb3J0X2xhbmd1YWdlIjogInJ1IiwNCiAgImZvb3Rlcl9ub3RlIjogItCY0L3QtNC40LLQuNC00YPQsNC70YzQvdGL0Lkg0LrQvtC80LzQtdGA0YfQtdGB0LrQuNC5INGA0LDQt9Cx0L7RgCDCtyDQodC40YHRgtC10LzQsCDQlNC20LnQvtGC0LjRiCAo0JvQsNGF0LjRgNC4KSIsDQogICJkaXNjbGFpbWVyX3RleHQiOiAi0JTQsNC90L3Ri9C5INC+0YLRh9GR0YIg0YHQvtGB0YLQsNCy0LvQtdC9INC90LAg0L7RgdC90L7QstC1INGC0YDQsNC00LjRhtC40L7QvdC90L7QuSDRgdC40YHRgtC10LzRiyDQstC10LTQuNGH0LXRgdC60L7QuSDQsNGB0YLRgNC+0LvQvtCz0LjQuCDQlNC20LnQvtGC0LjRiCDQuCDQvdC+0YHQuNGCINC40L3RhNC+0YDQvNCw0YbQuNC+0L3QvdC+LdC60L7QvdGB0YPQu9GM0YLQsNGC0LjQstC90YvQuSDRhdCw0YDQsNC60YLQtdGALiDQkNGB0YLRgNC+0LvQvtCz0LjRh9C10YHQutC40Lkg0LDQvdCw0LvQuNC3INC+0L/QuNGB0YvQstCw0LXRgiDRgdC60LvQvtC90L3QvtGB0YLQuCwg0YDQtdGB0YPRgNGB0L3Ri9C1INC/0LXRgNC40L7QtNGLINC4INC30L7QvdGLINCy0L3QuNC80LDQvdC40Y8sINC90L4g0L3QtSDQt9Cw0LzQtdC90Y/QtdGCINC80LXQtNC40YbQuNC90YHQutGD0Y4g0LTQuNCw0LPQvdC+0YHRgtC40LrRgywg0L/RgdC40YXQvtGC0LXRgNCw0L/QuNGOLCDRjtGA0LjQtNC40YfQtdGB0LrRg9GOINC40LvQuCDQuNC90LLQtdGB0YLQuNGG0LjQvtC90L3Rg9GOINC60L7QvdGB0YPQu9GM0YLQsNGG0LjRji4g0JLRgdC1INC20LjQt9C90LXQvdC90YvQtSDRgNC10YjQtdC90LjRjyDQv9GA0LjQvdC40LzQsNGO0YLRgdGPINCy0LDQvNC4INGB0LLQvtCx0L7QtNC90L4g0Lgg0L7RgdC+0LfQvdCw0L3QvdC+LiIsDQogICJ1cHNlbGxfb2ZmZXIiOiB7DQogICAgInRpdGxlIjogItCh0LvQtdC00YPRjtGJ0LjQuSDRiNCw0LMg0LTQu9GPINGD0LPQu9GD0LHQu9C10L3QuNGPIiwNCiAgICAiZGVzY3JpcHRpb24iOiAi0J3QsNGC0LDQu9GM0L3QsNGPINC60LDRgNGC0LAg0L/QvtC60LDQt9GL0LLQsNC10YIg0LLQsNGIINC70LjRh9C90YvQuSDRhNGD0L3QtNCw0LzQtdC90YIuINCa0L7Qs9C00LAg0LfQsNGF0L7Rh9C10YLRgdGPINGD0LLQuNC00LXRgtGMINC00LjQvdCw0LzQuNC60YMg0LIg0YHQvtGO0LfQtSDQuNC70Lgg0L/Qu9Cw0L3QuNGA0L7QstCw0YLRjCDQs9C+0LQsINCy0YvQsdC10YDQuNGC0LUg0L/QvtC00YXQvtC00Y/RidC10LUg0L/RgNC+0LTQvtC70LbQtdC90LjQtToiLA0KICAgICJvcHRpb25zIjogWw0KICAgICAgew0KICAgICAgICAibmFtZSI6ICLQodC+0LLQvNC10YHRgtC40LzQvtGB0YLRjCDQv9Cw0YDRiyAo0JLQuNCy0LDRhdCwLdCh0LjQvdCw0YHRgtGA0LjRjykiLA0KICAgICAgICAic3VtbWFyeSI6ICLQk9C70YPQsdC+0LrQuNC5INGA0LDQt9Cx0L7RgCDRjdC80L7RhtC40L7QvdCw0LvRjNC90L7Qs9C+INGA0LXQt9C+0L3QsNC90YHQsCwg0JDRiNGC0LDQutGD0YLRiyAoMzYg0LHQsNC70LvQvtCyKSwg0L7QsdGJ0LjRhSDQt9Cw0LTQsNGHINC4INGB0LjQvdGF0YDQvtC90LjQt9Cw0YbQuNC4INC/0LXRgNC40L7QtNC+0LIg0LTQstGD0YUg0L/QsNGA0YLQvdGR0YDQvtCyLiINCiAgICAgIH0sDQogICAgICB7DQogICAgICAgICJuYW1lIjogItCh0LXQvNC10LnQvdCw0Y8g0YHQuNGB0YLQtdC80LAg0Lgg0LrQsNGA0YLQsCDRgNC10LHRkdC90LrQsCIsDQogICAgICAgICJzdW1tYXJ5IjogItCf0L7QvdC40LzQsNC90LjQtSDRgtCw0LvQsNC90YLQvtCyINC00LXRgtC10LksINGB0YLQuNC70Y8g0L/QvtC00LTQtdGA0LbQutC4INCyINGB0LXQvNGM0LUg0Lgg0L7QsdGJ0LjRhSDRgNC10YHRg9GA0YHQvdGL0YUg0YbQuNC60LvQvtCyLiINCiAgICAgIH0sDQogICAgICB7DQogICAgICAgICJuYW1lIjogItCf0LXRgNGB0L7QvdCw0LvRjNC90YvQuSDQv9GA0L7Qs9C90L7QtyDQvdCwINCz0L7QtCAo0JLQsNGA0YjQsNC/0YXQsNC70LAgKyDQk9C+0YfQsNGA0LApIiwNCiAgICAgICAgInN1bW1hcnkiOiAi0J/QvtC80LXRgdGP0YfQvdCw0Y8g0LrQsNGA0YLQsCDQstC+0LfQvNC+0LbQvdC+0YHRgtC10LksINCx0LvQsNCz0L7Qv9GA0LjRj9GC0L3Ri9GFINC+0LrQvtC9INC00LvRjyDRgdC00LXQu9C+0LosINC/0LXRgNC10LXQt9C00LAg0Lgg0LLQsNC20L3Ri9GFINGB0YLQsNGA0YLQvtCyLiINCiAgICAgIH0NCiAgICBdLA0KICAgICJjdGFfdGV4dCI6ICLQndCw0L/QuNGI0LjRgtC1INCyIFRlbGVncmFtINC00LvRjyDQv9C+0LTQsdC+0YDQsCDRg9C00L7QsdC90L7Qs9C+INGE0L7RgNC80LDRgtCwINC/0YDQvtC00L7Qu9C20LXQvdC40Y8uIg0KICB9DQp9DQo="

SIGN_NAMES_RU = {
    1: "Овен", 2: "Телец", 3: "Близнецы", 4: "Рак",
    5: "Лев", 6: "Дева", 7: "Весы", 8: "Скорпион",
    9: "Стрелец", 10: "Козерог", 11: "Водолей", 12: "Рыбы",
}

SIGN_SHORT_RU = {
    1: "Овн", 2: "Тел", 3: "Блз", 4: "Рак",
    5: "Лев", 6: "Дев", 7: "Вес", 8: "Скр",
    9: "Стр", 10: "Коз", 11: "Вод", 12: "Рыб",
}

SIGN_SYMBOLS = {
    1: "♈", 2: "♉", 3: "♊", 4: "♋",
    5: "♌", 6: "♍", 7: "♎", 8: "♏",
    9: "♐", 10: "♑", 11: "♒", 12: "♓",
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
    1:  {"signX": 200, "signY": 74,  "textX": 200, "textY": 122, "maxPerRow": 2},
    2:  {"signX": 105, "signY": 84,  "textX": 105, "textY": 42,  "maxPerRow": 2},
    3:  {"signX": 84,  "signY": 106, "textX": 44,  "textY": 100, "maxPerRow": 1},
    4:  {"signX": 152, "signY": 204, "textX": 86,  "textY": 196, "maxPerRow": 2},
    5:  {"signX": 84,  "signY": 296, "textX": 44,  "textY": 292, "maxPerRow": 1},
    6:  {"signX": 105, "signY": 318, "textX": 105, "textY": 356, "maxPerRow": 2},
    7:  {"signX": 200, "signY": 230, "textX": 200, "textY": 304, "maxPerRow": 2},
    8:  {"signX": 295, "signY": 318, "textX": 295, "textY": 356, "maxPerRow": 2},
    9:  {"signX": 316, "signY": 296, "textX": 356, "textY": 292, "maxPerRow": 1},
    10: {"signX": 248, "signY": 204, "textX": 314, "textY": 196, "maxPerRow": 2},
    11: {"signX": 316, "signY": 106, "textX": 356, "textY": 100, "maxPerRow": 1},
    12: {"signX": 295, "signY": 84,  "textX": 295, "textY": 42,  "maxPerRow": 2},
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
    if is_d9:
        r_flag = "ʳ" if planet.get("retrograde") and planet.get("code") not in ("Rahu", "Ketu") else ""
        return f"{label}{r_flag}"
    deg_int = round(float(planet.get("degree", 0)))
    suffix = f" {deg_int}°"
    if planet.get("retrograde") and planet.get("code") not in ("Rahu", "Ketu"):
        suffix += "ʳ"
    if planet.get("dignity") == "exalted":
        suffix += "↑"
    elif planet.get("dignity") == "debilitated":
        suffix += "↓"
    if planet.get("combust"):
        suffix += "*"
    return f"{label}{suffix}"


def build_north_indian_svg(asc_sign_num: int, planets: list, is_d9: bool = False, center_label: str = "D1 Раши") -> str:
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
        '  <rect x="10" y="10" width="380" height="380" rx="4" fill="var(--chart-fill)" stroke="var(--chart-stroke)" stroke-width="1.4"/>',
        '  <line x1="10" y1="10" x2="390" y2="390" stroke="var(--chart-stroke)" stroke-width="1.1"/>',
        '  <line x1="390" y1="10" x2="10" y2="390" stroke="var(--chart-stroke)" stroke-width="1.1"/>',
        '  <polygon points="200,10 10,200 200,390 390,200" fill="none" stroke="var(--chart-stroke)" stroke-width="1.2"/>',
    ]

    for h in range(1, 13):
        cfg = HOUSE_COORDS[h]
        h_data = houses[h]
        if h == 1:
            lines.append(
                '  <text x="200" y="57" text-anchor="middle" font-size="8.5" font-weight="700" '
                'letter-spacing="0.8" fill="var(--accent)" font-family="DejaVu Sans, Segoe UI, Arial, sans-serif">ЛАГНА</text>'
            )
            lines.append(
                f'  <text x="200" y="{cfg["signY"]}" text-anchor="middle" font-size="10.5" font-weight="700" '
                f'fill="var(--text-muted)" font-family="DejaVu Sans, Segoe UI, Arial, sans-serif">{h_data["sign_num"]} · {esc(SIGN_SHORT_RU.get(h_data["sign_num"], ""))}</text>'
            )
        else:
            lines.append(
                f'  <text x="{cfg["signX"]}" y="{cfg["signY"]}" text-anchor="middle" font-size="10" '
                f'font-weight="600" fill="var(--text-muted)" font-family="DejaVu Sans, Segoe UI, Arial, sans-serif">{h_data["sign_num"]}</text>'
            )
        items = h_data["items"]
        if items:
            max_r = cfg["maxPerRow"]
            rows = ["  ".join(items[i : i + max_r]) for i in range(0, len(items), max_r)]
            line_h = 13
            start_y = cfg["textY"] - ((len(rows) - 1) * line_h) / 2.0
            for idx, row_text in enumerate(rows):
                y_pos = round(start_y + idx * line_h)
                lines.append(
                    f'  <text x="{cfg["textX"]}" y="{y_pos}" text-anchor="middle" font-size="10.5" '
                    f'font-weight="700" fill="var(--text-main)" font-family="DejaVu Sans, Segoe UI, Arial, sans-serif">{esc(row_text)}</text>'
                )

    lines.append('  <rect x="164" y="191" width="72" height="18" rx="4" fill="var(--chart-fill)" stroke="var(--border)" stroke-width="0.8"/>')
    lines.append(
        f'  <text x="200" y="203.5" text-anchor="middle" font-size="9.5" font-weight="700" '
        f'fill="var(--text-muted)" font-family="DejaVu Sans, Segoe UI, Arial, sans-serif">{esc(center_label)}</text>'
    )
    lines.append("</svg>")
    return "\n".join(lines)


def render_dasha_timeline(chart: dict) -> str:
    dashas = chart.get("vimshottari_dasha") or {}
    cycle = dashas.get("mahadasha_cycle")
    desc = (dashas.get("birth_balance") or {}).get("description")
    balance_note = f'<div class="dasha-balance-note">{esc(desc)}</div>' if desc else ""

    rows_html = []
    if isinstance(cycle, list) and cycle:
        cur_lord = (dashas.get("current_mahadasha") or {}).get("lord")
        for item in cycle:
            active = item.get("is_current") or item.get("lord") == cur_lord
            pct = min(100, max(12, round((float(item.get("years", 6)) / 20.0) * 100)))
            rows_html.append(
                f'<div class="dt-row {"active" if active else ""}">'
                f'<div class="dt-lord">{esc(item.get("lord_ru"))}</div>'
                f'<div class="dt-track"><div class="dt-fill" style="width: {pct}%;"></div></div>'
                f'<div class="dt-dates">{esc(item.get("start_year"))} – {esc(item.get("end_year"))}</div></div>'
            )
    else:
        tl = dashas.get("timeline_3_5_years") or []
        if not tl:
            return ""
        for idx, item in enumerate(tl):
            rows_html.append(
                f'<div class="dt-row {"active" if idx == 0 else ""}">'
                f'<div class="dt-lord">{esc(item.get("mahadasha"))}/{esc(item.get("antardasha"))}</div>'
                f'<div class="dt-track"><div class="dt-fill" style="width: {78 if idx == 0 else 55}%;"></div></div>'
                f'<div class="dt-dates">{esc(str(item.get("start", ""))[:4])} – {esc(str(item.get("end", ""))[:4])}</div></div>'
            )

    panch = chart.get("panchanga") or {}
    return (
        f'<div class="infographic-card">'
        f'<div class="infographic-card-head"><h3 class="infographic-card-title">Таймлайн периодов Вимшоттари Даша</h3>'
        f'<span class="infographic-card-meta">Накшатра Луны: {esc(panch.get("nakshatra", ""))} ({esc(panch.get("nakshatra_lord", ""))})</span></div>'
        f'{balance_note}<div class="dasha-timeline">{"".join(rows_html)}</div></div>'
    )


def render_ashtakavarga_heatmap(chart: dict) -> str:
    av = chart.get("ashtakavarga") or {}
    rows = av.get("sarvashtakavarga")
    if not isinstance(rows, list) or len(rows) != 12:
        return ""
    rows_html = []
    for row in rows:
        b = int(row.get("bindus", 0))
        alpha = min(0.66, max(0.10, (b - 17) / 24.0))
        sym = row.get("symbol") or SIGN_SYMBOLS.get(row.get("sign_num"), "")
        house_lbl = f'<span class="av-house-muted">{esc(row.get("house"))} дом</span>' if row.get("house") else ""
        rows_html.append(
            f'<tr><td><div class="av-sign-cell"><span>{esc(sym)} {esc(row.get("sign_ru"))}</span>{house_lbl}</div></td>'
            f'<td><div class="av-heat-cell" style="background: rgba(224, 96, 86, {alpha:.2f});">{esc(b)}</div></td></tr>'
        )
    total = av.get("total") or sum(int(r.get("bindus", 0)) for r in rows)
    return (
        f'<div class="infographic-card"><div class="infographic-card-head">'
        f'<h3 class="infographic-card-title">Сарваштакаварга</h3>'
        f'<span class="infographic-card-meta">12 знаков · Бинду</span></div>'
        f'<table class="av-table"><thead><tr><th>Знак</th><th>Бинду</th></tr></thead>'
        f'<tbody>{"".join(rows_html)}<tr class="av-total-row"><td>Итого по карте</td><td style="text-align: center;">{esc(total)}</td></tr></tbody></table></div>'
    )


def render_shadbala_chart(chart: dict) -> str:
    sb = chart.get("shadbala")
    if not isinstance(sb, list) or not sb:
        return ""
    max_rupas = max([10.0] + [float(s.get("total_rupas", 0)) for s in sb])
    rows_html = []
    for item in sb:
        c = item.get("components") or {}
        seg = lambda v: f"{max(0.0, (float(v or 0) / max_rupas) * 100.0):.2f}"
        st = item.get("status", "adequate")
        st_cls = "status-strong" if st == "strong" else ("status-low" if st == "low" else "status-adequate")
        st_lbl = item.get("status_ru") or ("сильная" if st == "strong" else ("ниже нормы" if st == "low" else "достаточно"))
        rows_html.append(
            f'<div class="sb-row"><div class="sb-planet">{esc(item.get("symbol", ""))} {esc(item.get("code_ru"))} '
            f'<span class="sb-rank">#{esc(item.get("rank", ""))}</span></div>'
            f'<div class="sb-track">'
            f'<div class="sb-bar sb-seg-sthana" style="width:{seg(c.get("sthana"))}%"></div>'
            f'<div class="sb-bar sb-seg-dig" style="width:{seg(c.get("dig"))}%"></div>'
            f'<div class="sb-bar sb-seg-kala" style="width:{seg(c.get("kala"))}%"></div>'
            f'<div class="sb-bar sb-seg-chesta" style="width:{seg(c.get("chesta"))}%"></div>'
            f'<div class="sb-bar sb-seg-naisargika" style="width:{seg(c.get("naisargika"))}%"></div>'
            f'<div class="sb-bar sb-seg-drik" style="width:{seg(c.get("drik"))}%"></div>'
            f'</div><div class="sb-score"><span>{float(item.get("total_rupas", 0)):.2f} / {float(item.get("required_rupas", 0)):.1f}</span>'
            f'<span class="status-pill {st_cls}">{esc(st_lbl)}</span></div></div>'
        )
    return (
        f'<div class="infographic-card"><div class="infographic-card-head">'
        f'<h3 class="infographic-card-title">Шадбала (сила планет)</h3>'
        f'<span class="infographic-card-meta">6 компонент · Рупы</span></div>'
        f'<div class="shadbala-list">{"".join(rows_html)}</div>'
        f'<div class="sb-legend">'
        f'<span class="sb-legend-item"><span class="sb-dot sb-seg-sthana"></span>Стхана (место)</span>'
        f'<span class="sb-legend-item"><span class="sb-dot sb-seg-dig"></span>Диг (направление)</span>'
        f'<span class="sb-legend-item"><span class="sb-dot sb-seg-kala"></span>Кала (время)</span>'
        f'<span class="sb-legend-item"><span class="sb-dot sb-seg-chesta"></span>Чешта (движение)</span>'
        f'<span class="sb-legend-item"><span class="sb-dot sb-seg-naisargika"></span>Найсаргика (природная)</span>'
        f'<span class="sb-legend-item"><span class="sb-dot sb-seg-drik"></span>Дрик (аспекты)</span>'
        f'</div></div>'
    )


def render_elements_and_transits_widget(chart: dict) -> str:
    counts = {"Огонь": 0, "Земля": 0, "Воздух": 0, "Вода": 0}
    for p in chart.get("planets", []):
        s = int(p.get("sign_num", 0))
        if s in (1, 5, 9):
            counts["Огонь"] += 1
        elif s in (2, 6, 10):
            counts["Земля"] += 1
        elif s in (3, 7, 11):
            counts["Воздух"] += 1
        elif s in (4, 8, 12):
            counts["Вода"] += 1

    palette = [
        ("Огонь", "#dc6832", counts["Огонь"]),
        ("Земля", "#8a6b3e", counts["Земля"]),
        ("Воздух", "#3b73b9", counts["Воздух"]),
        ("Вода", "#2b8a78", counts["Вода"]),
    ]
    r = 34
    circ = 2 * math.pi * r
    offset = 0.0
    arcs = []
    bars = []
    for name, color, cnt in palette:
        if cnt > 0:
            seg_len = (cnt / 9.0) * circ
            arcs.append(
                f'<circle cx="48" cy="48" r="{r}" fill="none" stroke="{color}" stroke-width="11" '
                f'stroke-dasharray="{seg_len:.2f} {(circ - seg_len):.2f}" stroke-dashoffset="{(-offset):.2f}" transform="rotate(-90 48 48)"/>'
            )
            offset += seg_len
        pct = round((cnt / 9.0) * 100)
        bars.append(
            f'<div class="el-row"><div class="el-row-top"><span>{name}</span><span><strong>{cnt}</strong> ({pct}%)</span></div>'
            f'<div class="el-track"><div class="el-fill" style="width:{pct}%; background:{color};"></div></div></div>'
        )

    tr = chart.get("transits") or {}
    tr_items = []
    if tr.get("saturn_sign_ru"):
        h_l = f" · {esc(tr['saturn_house_from_lagna'])}-й от Лагны" if tr.get("saturn_house_from_lagna") else ""
        h_m = f" / {esc(tr['saturn_house_from_moon'])}-й от Луны" if tr.get("saturn_house_from_moon") else ""
        tr_items.append(f'<div class="transit-item"><span class="planet-pill">Сатурн</span><span>{esc(tr["saturn_sign_ru"])}{h_l}{h_m}</span></div>')
    if tr.get("jupiter_sign_ru"):
        h_m = f" · {esc(tr['jupiter_house_from_moon'])}-й от Луны" if tr.get("jupiter_house_from_moon") else ""
        tr_items.append(f'<div class="transit-item"><span class="planet-pill">Юпитер</span><span>{esc(tr["jupiter_sign_ru"])}{h_m}</span></div>')
    if tr.get("rahu_ketu_axis"):
        tr_items.append(f'<div class="transit-item"><span class="planet-pill">Раху / Кету</span><span>Ось {esc(tr["rahu_ketu_axis"])}</span></div>')

    dosha_html = ""
    if chart.get("doshas"):
        chips = []
        for d in chart["doshas"]:
            st = d.get("status", "absent")
            cls = "status-present" if st == "present" else ("status-cancelled" if st == "cancelled" else "status-absent")
            chips.append(f'<div class="dosha-chip"><span>{esc(d.get("name"))}</span><span class="status-pill {cls}">{esc(d.get("status_ru"))}</span></div>')
        dosha_html = f'<div class="dosha-pills">{"".join(chips)}</div>'

    return (
        f'<div class="infographic-duo">'
        f'<div class="infographic-card" style="margin-bottom:0;"><div class="infographic-card-head">'
        f'<h3 class="infographic-card-title">Баланс стихий (Таттвы)</h3><span class="infographic-card-meta">9 планет D1</span></div>'
        f'<div class="elements-wrap"><svg width="96" height="96" viewBox="0 0 96 96" xmlns="http://www.w3.org/2000/svg">'
        f'<circle cx="48" cy="48" r="{r}" fill="none" stroke="#eceae4" stroke-width="11"/>{"".join(arcs)}'
        f'<text x="48" y="46" text-anchor="middle" font-size="13" font-weight="700" fill="var(--text-main)" font-family="DejaVu Sans, Segoe UI, Arial, sans-serif">9</text>'
        f'<text x="48" y="58" text-anchor="middle" font-size="8" fill="var(--text-muted)" font-family="DejaVu Sans, Segoe UI, Arial, sans-serif">грах</text></svg>'
        f'<div class="el-bars">{"".join(bars)}</div></div></div>'
        f'<div class="infographic-card" style="margin-bottom:0;"><div class="infographic-card-head">'
        f'<h3 class="infographic-card-title">Транзиты (Гочара) и Доши</h3><span class="infographic-card-meta">{esc(tr.get("reference_date", ""))}</span></div>'
        f'<div class="transit-pills">{"".join(tr_items)}</div>{dosha_html}</div></div>'
    )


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
    d1_svg = build_north_indian_svg(d1_asc, chart["planets"], is_d9=False, center_label="Чандра" if is_chandra_mode else "D1 Раши")

    if not is_chandra_mode and lagna.get("d9_lagna_sign_num"):
        d9_asc = lagna["d9_lagna_sign_num"]
        d9_svg = build_north_indian_svg(d9_asc, chart["planets"], is_d9=True, center_label="D9 Навамша")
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
    <section class="infographic-page">
      <div class="section-eyebrow">Визуальная аналитика карты</div>
      <h2 style="font-size: 15pt; margin-bottom: 10px;">Сила планет, домов и ритмы времени</h2>
      {render_elements_and_transits_widget(chart)}
      {render_dasha_timeline(chart)}
      {f'<div class="infographic-duo" style="grid-template-columns: 0.85fr 1.15fr;">{render_ashtakavarga_heatmap(chart)}{render_shadbala_chart(chart)}</div>' if (chart.get("ashtakavarga") and chart.get("shadbala")) else (render_ashtakavarga_heatmap(chart) + render_shadbala_chart(chart))}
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

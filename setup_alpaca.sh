#!/bin/zsh -f

(
  set +x
  set -e
  cd -- "${0:A:h}"

  if [[ ! -x .venv/bin/python ]]; then
    print -u2 -- 'QuantSight AI needs its project virtual environment before verification.'
    exit 1
  fi
  if [[ ! -t 0 ]]; then
    print -u2 -- 'Run this script in a macOS Terminal window to enter credentials privately.'
    exit 1
  fi

  IFS= read -rs 'APCA_API_KEY_ID?Alpaca key ID: '
  printf '\n'
  IFS= read -rs 'APCA_API_SECRET_KEY?Alpaca secret key: '
  printf '\n'
  if [[ -z $APCA_API_KEY_ID || -z $APCA_API_SECRET_KEY ]]; then
    print -u2 -- 'Both an Alpaca key ID and secret key are required.'
    exit 1
  fi

  export APCA_API_KEY_ID APCA_API_SECRET_KEY
  PYTHONPATH="$PWD/src" .venv/bin/python -B - <<'PY'
from datetime import datetime, timezone

from quantsight.data import MarketDataStore
from quantsight.provider import HISTORY_START, STOCK_NAMES, MarketDataError
from quantsight.sessions import NEW_YORK

now = datetime.now(timezone.utc)
end = now.astimezone(NEW_YORK).date()
store = MarketDataStore(".quantsight/alpaca-sip.sqlite")
try:
    coverage = store.refresh_many(tuple(STOCK_NAMES), HISTORY_START, end, now=now)
except MarketDataError as error:
    raise SystemExit(str(error)) from None

print("Alpaca SIP market data refreshed")
for ticker, row in coverage.items():
    print(f"{ticker}: {row.bars:,} bars, latest {row.latest or 'unavailable'}, {row.missing:,} missing sessions")
if any(not row.bars for row in coverage.values()):
    raise SystemExit("One or more symbols still have no cached bars.")
PY
)

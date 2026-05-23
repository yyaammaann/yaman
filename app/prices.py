"""Synthetic price feed.

- TRY bread-wheat index: 60% TMO reference + 40% CBOT-equivalent
- USD/TRY and EUR/TRY FX random-walks
- Global commodity prices in USD: CBOT wheat (USD/ton), live cattle (USD/head),
  Parmigiano (EUR/kg), Pecorino (EUR/kg)
"""
from __future__ import annotations

import asyncio
import math
import random
from collections import deque
from dataclasses import dataclass, asdict
from datetime import datetime
from typing import Deque, List, Optional

from app.config import TICK_INTERVAL, USD_TRY_DEFAULT, EUR_TRY_DEFAULT

_BASE = 18500.0
_HISTORY_CAP = 720


@dataclass
class Tick:
    timestamp: str
    price_try: float
    component_tmo_ref: float
    component_cbot_try: float
    usd_try: float
    eur_try: float
    wheat_cbot_usd: float       # USD per ton (global CBOT wheat)
    cattle_live_usd: float      # USD per head (live cattle)
    parmigiano_eur_kg: float    # EUR per kg
    pecorino_eur_kg: float      # EUR per kg

    def as_dict(self) -> dict:
        return asdict(self)


class PriceEngine:
    def __init__(self, seed: Optional[int] = None) -> None:
        self._rng = random.Random(seed)
        self._tmo = _BASE * 0.95
        self._cbot = _BASE * 1.075
        self._usd_try = USD_TRY_DEFAULT
        self._eur_try = EUR_TRY_DEFAULT
        self._wheat_cbot_usd = 280.0      # USD/ton
        self._cattle_live_usd = 1850.0    # USD/head
        self._parmigiano_eur = 24.0       # EUR/kg
        self._pecorino_eur = 18.0         # EUR/kg
        self._t = 0
        self._history: Deque[Tick] = deque(maxlen=_HISTORY_CAP)
        self._subscribers: List[asyncio.Queue] = []
        self._task: Optional[asyncio.Task] = None

    @staticmethod
    def _walk(value: float, anchor: float, vol: float, revert: float, rng: random.Random,
              lo: float, hi: float) -> float:
        noise = rng.gauss(0, vol)
        pull = (anchor - value) * revert
        return max(lo, min(hi, value + noise + pull))

    def _step(self) -> Tick:
        self._t += 1

        # TRY wheat index
        self._tmo = self._walk(self._tmo, _BASE * 0.95, _BASE * 0.0010, 0.003,
                               self._rng, 15000.0, 25000.0)
        cbot_trend = math.sin(self._t / 50.0) * _BASE * 0.0020
        self._cbot = self._walk(self._cbot + cbot_trend, _BASE * 1.075, _BASE * 0.0025, 0.004,
                                self._rng, 15000.0, 28000.0)
        price = 0.6 * self._tmo + 0.4 * self._cbot

        # FX
        self._usd_try = self._walk(self._usd_try, USD_TRY_DEFAULT, 0.06, 0.004,
                                    self._rng, 25.0, 50.0)
        self._eur_try = self._walk(self._eur_try, EUR_TRY_DEFAULT, 0.07, 0.004,
                                    self._rng, 27.0, 55.0)

        # Global commodities
        self._wheat_cbot_usd = self._walk(self._wheat_cbot_usd, 280.0, 0.8, 0.005,
                                           self._rng, 180.0, 420.0)
        self._cattle_live_usd = self._walk(self._cattle_live_usd, 1850.0, 4.5, 0.004,
                                            self._rng, 1200.0, 2600.0)
        self._parmigiano_eur = self._walk(self._parmigiano_eur, 24.0, 0.08, 0.006,
                                           self._rng, 16.0, 36.0)
        self._pecorino_eur = self._walk(self._pecorino_eur, 18.0, 0.06, 0.006,
                                         self._rng, 12.0, 28.0)

        tick = Tick(
            timestamp=datetime.utcnow().isoformat() + "Z",
            price_try=round(price, 2),
            component_tmo_ref=round(self._tmo, 2),
            component_cbot_try=round(self._cbot, 2),
            usd_try=round(self._usd_try, 4),
            eur_try=round(self._eur_try, 4),
            wheat_cbot_usd=round(self._wheat_cbot_usd, 2),
            cattle_live_usd=round(self._cattle_live_usd, 2),
            parmigiano_eur_kg=round(self._parmigiano_eur, 2),
            pecorino_eur_kg=round(self._pecorino_eur, 2),
        )
        self._history.append(tick)
        return tick

    def get_latest(self) -> dict:
        if not self._history:
            return self._step().as_dict()
        return self._history[-1].as_dict()

    def get_history(self, n: int = 60) -> list:
        items = list(self._history)
        return [t.as_dict() for t in items[-n:]]

    def subscribe(self) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue(maxsize=20)
        self._subscribers.append(q)
        return q

    def unsubscribe(self, q: asyncio.Queue) -> None:
        try:
            self._subscribers.remove(q)
        except ValueError:
            pass

    async def _run(self) -> None:
        from app.db import SessionLocal
        from app.models import IndexTick
        from app.matching import match_orders_on_tick

        for _ in range(120):
            self._step()

        while True:
            await asyncio.sleep(TICK_INTERVAL)
            tick = self._step()

            db = SessionLocal()
            try:
                db.add(IndexTick(
                    timestamp=datetime.fromisoformat(tick.timestamp.rstrip("Z")),
                    price_try=tick.price_try,
                    component_tmo_ref=tick.component_tmo_ref,
                    component_cbot_try=tick.component_cbot_try,
                ))
                db.commit()
            except Exception:
                db.rollback()
            finally:
                db.close()

            # Match any limit orders whose price condition is met by this tick
            try:
                match_orders_on_tick(tick.as_dict())
            except Exception as exc:
                print(f"[YAMAN] matching crash: {exc}")

            dead = []
            for q in self._subscribers:
                try:
                    q.put_nowait(tick)
                except asyncio.QueueFull:
                    dead.append(q)
            for q in dead:
                self.unsubscribe(q)

    def start(self) -> None:
        if self._task is None or self._task.done():
            self._task = asyncio.create_task(self._run())

    def stop(self) -> None:
        if self._task and not self._task.done():
            self._task.cancel()


price_engine = PriceEngine(seed=20260523)

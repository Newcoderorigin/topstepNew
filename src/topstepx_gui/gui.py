"""Tkinter based GUI for displaying TopstepX gateway data."""

from __future__ import annotations

import asyncio
import logging
import threading
from dataclasses import dataclass
from datetime import datetime
from queue import Empty, Queue
from typing import Optional
import tkinter as tk
from tkinter import messagebox, ttk

from .api_client import ApiError, TopstepXClient
from .config import GatewayConfig
from .data_models import MarketSnapshot, UserSnapshot
from .state import SnapshotState

_LOG = logging.getLogger(__name__)


@dataclass(slots=True)
class SnapshotMessage:
    """Message transported from fetcher to GUI."""

    user: Optional[UserSnapshot]
    market: Optional[MarketSnapshot]
    error: Optional[Exception] = None


class DataFetcher:
    """Background worker fetching snapshots on an interval."""

    def __init__(self, client: TopstepXClient, config: GatewayConfig, queue: "Queue[SnapshotMessage]", stop_event: threading.Event) -> None:
        self._client = client
        self._config = config
        self._queue = queue
        self._stop_event = stop_event
        self._thread: Optional[threading.Thread] = None

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._thread = threading.Thread(target=self._run, name="TopstepXFetcher", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2)

    def _run(self) -> None:
        try:
            asyncio.run(self._run_async())
        except RuntimeError as exc:
            _LOG.exception("Fetcher failed: %s", exc)
            self._queue.put(SnapshotMessage(user=None, market=None, error=exc))

    async def _run_async(self) -> None:
        async with self._client.lifespan():
            while not self._stop_event.is_set():
                try:
                    user_task = asyncio.create_task(self._client.fetch_user_snapshot())
                    market_task = asyncio.create_task(self._client.fetch_market_snapshot())
                    user, market = await asyncio.gather(user_task, market_task)
                    self._queue.put(SnapshotMessage(user=user, market=market))
                except ApiError as exc:
                    _LOG.warning("Gateway error: %s", exc, exc_info=True)
                    self._queue.put(SnapshotMessage(user=None, market=None, error=exc))
                except Exception as exc:  # pragma: no cover - defensive branch
                    _LOG.exception("Unexpected error while fetching snapshots")
                    self._queue.put(SnapshotMessage(user=None, market=None, error=exc))
                await asyncio.sleep(self._config.refresh_interval)


class Application(tk.Tk):
    """Tkinter application showing user and market data."""

    def __init__(self, client: TopstepXClient, config: GatewayConfig) -> None:
        super().__init__()
        self.title("TopstepX Gateway Monitor")
        self.geometry("640x360")
        self.resizable(False, False)

        self._queue: "Queue[SnapshotMessage]" = Queue(maxsize=32)
        self._stop_event = threading.Event()
        self._state = SnapshotState()
        self._fetcher = DataFetcher(client, config, self._queue, self._stop_event)
        self._status_var = tk.StringVar(value="Initializing...")

        self._build_layout()
        self._fetcher.start()
        self.after(200, self._process_queue)
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _build_layout(self) -> None:
        padding = {"padx": 12, "pady": 6}
        status_bar = ttk.Label(self, textvariable=self._status_var, anchor="w")
        status_bar.pack(fill=tk.X, **padding)

        frame = ttk.Frame(self)
        frame.pack(fill=tk.BOTH, expand=True, **padding)

        user_group = ttk.LabelFrame(frame, text="User Hub")
        user_group.grid(row=0, column=0, sticky="nsew", **padding)

        self._user_labels = {
            "user_id": self._add_labeled_value(user_group, "User ID"),
            "status": self._add_labeled_value(user_group, "Status"),
            "balance": self._add_labeled_value(user_group, "Balance"),
            "updated": self._add_labeled_value(user_group, "Last Update"),
        }

        market_group = ttk.LabelFrame(frame, text="Market Hub")
        market_group.grid(row=0, column=1, sticky="nsew", **padding)

        self._market_labels = {
            "symbol": self._add_labeled_value(market_group, "Symbol"),
            "price": self._add_labeled_value(market_group, "Price"),
            "volume": self._add_labeled_value(market_group, "Volume"),
            "change": self._add_labeled_value(market_group, "Change %"),
            "updated": self._add_labeled_value(market_group, "Last Update"),
        }

        frame.columnconfigure(0, weight=1)
        frame.columnconfigure(1, weight=1)

    def _add_labeled_value(self, parent: ttk.LabelFrame, label: str) -> ttk.Label:
        container = ttk.Frame(parent)
        container.pack(anchor="w", fill=tk.X, padx=8, pady=4)
        ttk.Label(container, text=f"{label}:", width=14, anchor="w").pack(side=tk.LEFT)
        value_label = ttk.Label(container, text="-", anchor="w")
        value_label.pack(side=tk.LEFT, fill=tk.X, expand=True)
        return value_label

    def _process_queue(self) -> None:
        try:
            while True:
                message = self._queue.get_nowait()
                if message.error:
                    self._status_var.set(f"Error: {message.error}")
                    user, market = self._state.read()
                else:
                    self._status_var.set("Live data refreshed")
                    self._state.update(message.user, message.market)
                    user, market = self._state.read()
                self._update_display(user, market)
        except Empty:
            pass
        finally:
            self.after(200, self._process_queue)

    def _update_display(self, user: Optional[UserSnapshot], market: Optional[MarketSnapshot]) -> None:
        if user:
            self._user_labels["user_id"].configure(text=user.user_id)
            self._user_labels["status"].configure(text=user.account_status)
            self._user_labels["balance"].configure(text=f"${user.balance:,.2f}")
            self._user_labels["updated"].configure(text=self._format_timestamp(user.last_update))
        if market:
            self._market_labels["symbol"].configure(text=market.symbol)
            self._market_labels["price"].configure(text=f"{market.price:,.2f}")
            self._market_labels["volume"].configure(text=f"{market.volume:,}")
            self._market_labels["change"].configure(text=f"{market.change_percent:+.2f}%")
            self._market_labels["updated"].configure(text=self._format_timestamp(market.last_update))

    @staticmethod
    def _format_timestamp(value: datetime) -> str:
        return value.astimezone().strftime("%Y-%m-%d %H:%M:%S %Z")

    def _on_close(self) -> None:
        if messagebox.askokcancel("Quit", "Do you want to exit the TopstepX monitor?"):
            self._stop_event.set()
            self._fetcher.stop()
            self.destroy()


def run_gui(client: TopstepXClient, config: GatewayConfig) -> None:
    app = Application(client, config)
    app.mainloop()

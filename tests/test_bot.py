import asyncio
import sys
import types
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import bot  # noqa: E402


class BotTests(unittest.TestCase):
    def test_source_with_urls_is_not_fetched(self):
        source = ("-- This file was protected using Luraph Obfuscator v14.7 [https://lura.ph/]\n"
                  "return({})")
        self.assertIsNone(bot.loadstring_url(source))
        self.assertIsNone(bot.loadstring_url('local x = "https://example.com/a"'))

    def test_loader_and_bare_url_are_fetched(self):
        for text in ("https://example.com/a.lua", "<https://example.com/a.lua>",
                     'loadstring(game:HttpGet("https://example.com/a.lua"))()',
                     '```loadstring(game:HttpGet("https://example.com/a.lua", true))()```'):
            self.assertEqual(bot.loadstring_url(text), "https://example.com/a.lua", text)

    def test_private_hosts_are_blocked(self):
        for host in ("127.0.0.1", "10.0.0.1", "localhost"):
            with self.assertRaises(ValueError):
                bot.resolve_public_host(host, 80)

    def test_large_output_is_zipped(self):
        guild = types.SimpleNamespace(filesize_limit=1000)
        self.assertEqual(bot.make_attachment("a" * 5000, "x.lua", guild).filename, "x.lua.zip")
        self.assertEqual(bot.make_attachment("a", "x.lua", guild).filename, "x.lua")

    def test_timeout_kills_child_processes(self):
        import subprocess, tempfile, time
        with tempfile.TemporaryDirectory() as folder:
            marker = Path(folder) / "alive"
            child = f"import time,pathlib; time.sleep(2); pathlib.Path({str(marker)!r}).touch()"
            parent = f"import subprocess,sys,time; subprocess.Popen([sys.executable,'-c',{child!r}]); time.sleep(9)"
            with self.assertRaises(subprocess.TimeoutExpired):
                bot.run_process([sys.executable, "-c", parent], 1)
            time.sleep(2)
            self.assertFalse(marker.exists())


class FlowTests(unittest.IsolatedAsyncioTestCase):
    def interaction(self, user_id, sent, expired=False):
        async def followup(**kwargs):
            sent.append(("followup", kwargs))

        async def channel(**kwargs):
            sent.append(("channel", kwargs))

        return types.SimpleNamespace(
            user=types.SimpleNamespace(id=user_id, display_name="u", mention="<@1>"),
            guild=None, is_expired=lambda: expired,
            followup=types.SimpleNamespace(send=followup),
            channel=types.SimpleNamespace(send=channel))

    async def test_jobs_are_queued_and_expired_replies_use_channel(self):
        running, peak = 0, 0
        import threading, time
        lock = threading.Lock()

        def engine(source, version):
            nonlocal running, peak
            with lock:
                running += 1
                peak = max(peak, running)
            time.sleep(0.2)
            with lock:
                running -= 1
            return "print(1)", ""

        original, bot.run_engine = bot.run_engine, engine
        try:
            a, b, dup = [], [], []
            await asyncio.gather(
                bot.run_selected_deob(self.interaction(1, a), "x", "15"),
                bot.run_selected_deob(self.interaction(2, b, expired=True), "x", "15"),
                bot.run_selected_deob(self.interaction(1, dup), "x", "15"))
        finally:
            bot.run_engine = original
        self.assertEqual(peak, 1)
        self.assertEqual(a[-1][1]["file"].filename, "deobfuscated.lua")
        self.assertEqual(b[-1][0], "channel")
        self.assertIn("already have a job", dup[0][1]["content"])
        self.assertFalse(bot.active_users)


if __name__ == "__main__":
    unittest.main()

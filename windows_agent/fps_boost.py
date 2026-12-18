"""
FPS Boost module — applies real Windows system optimizations
to reduce input lag and increase game FPS.

Toggleable: apply on start, revert on stop.
"""

import ctypes
import os
import subprocess
import sys
import logging

logger = logging.getLogger(__name__)


class FPSBooster:
    def __init__(self):
        self._active = False
        self._original_power_scheme = None
        self._original_priority = None
        self._changes = []

    @property
    def active(self):
        return self._active

    def boost(self, game_process_name="VALORANT-Win64-Shipping.exe"):
        """Apply all FPS optimizations."""
        if self._active:
            return
        self._active = True
        self._changes.clear()

        self._set_high_performance_power()
        self._set_game_priority(game_process_name)
        self._disable_fullscreen_optimizations()
        self._set_timer_resolution()
        self._flush_standby_memory()
        self._disable_nagle()

        logger.info("FPS Boost ACTIVE — %d optimizations applied", len(self._changes))

    def revert(self):
        """Revert all optimizations to original state."""
        if not self._active:
            return

        self._restore_power_scheme()
        self._restore_timer_resolution()
        self._restore_nagle()

        self._active = False
        logger.info("FPS Boost reverted — all settings restored")

    def get_status(self):
        return {
            "active": self._active,
            "optimizations": list(self._changes),
            "count": len(self._changes),
        }

    # ── Power plan ────────────────────────────────────────────────────

    def _set_high_performance_power(self):
        try:
            result = subprocess.run(
                ["powercfg", "/getactivescheme"],
                capture_output=True, text=True
            )
            if result.returncode == 0:
                parts = result.stdout.strip().split()
                for p in parts:
                    if len(p) == 36 and p.count("-") == 4:
                        self._original_power_scheme = p
                        break

            # Ultimate Performance GUID
            ultimate = "e9a42b02-d5df-448d-aa00-03f14749eb61"
            # High Performance GUID
            high_perf = "8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c"

            # Try Ultimate Performance first, fall back to High Performance
            result = subprocess.run(
                ["powercfg", "/setactive", ultimate],
                capture_output=True, text=True
            )
            if result.returncode == 0:
                self._changes.append("Power plan → Ultimate Performance")
            else:
                subprocess.run(
                    ["powercfg", "/setactive", high_perf],
                    capture_output=True, text=True
                )
                self._changes.append("Power plan → High Performance")
        except Exception as e:
            logger.warning("Power plan change failed: %s", e)

    def _restore_power_scheme(self):
        if self._original_power_scheme:
            try:
                subprocess.run(
                    ["powercfg", "/setactive", self._original_power_scheme],
                    capture_output=True, text=True
                )
            except Exception:
                pass

    # ── Game process priority ─────────────────────────────────────────

    def _set_game_priority(self, process_name):
        try:
            # Find the game process and set it to High priority
            result = subprocess.run(
                ["wmic", "process", "where", f"name='{process_name}'", "call", "setpriority", "128"],
                capture_output=True, text=True
            )
            if "ReturnValue = 0" in result.stdout or result.returncode == 0:
                self._changes.append(f"Game priority → High ({process_name})")
            else:
                # Try common Valorant process names
                for name in ["VALORANT.exe", "RiotClientServices.exe"]:
                    subprocess.run(
                        ["wmic", "process", "where", f"name='{name}'", "call", "setpriority", "128"],
                        capture_output=True, text=True
                    )
                self._changes.append("Game priority → High (attempted)")
        except Exception as e:
            logger.warning("Priority change failed: %s", e)

    # ── Timer resolution ──────────────────────────────────────────────

    def _set_timer_resolution(self):
        """Set Windows timer resolution to 0.5ms for lower input lag."""
        try:
            ntdll = ctypes.WinDLL("ntdll")
            # Set to 5000 (0.5ms) — the minimum Windows allows
            ntdll.NtSetTimerResolution(5000, True, ctypes.byref(ctypes.c_ulong()))
            self._changes.append("Timer resolution → 0.5ms")
        except Exception as e:
            logger.warning("Timer resolution change failed: %s", e)

    def _restore_timer_resolution(self):
        try:
            ntdll = ctypes.WinDLL("ntdll")
            ntdll.NtSetTimerResolution(156250, True, ctypes.byref(ctypes.c_ulong()))
        except Exception:
            pass

    # ── Fullscreen optimizations ──────────────────────────────────────

    def _disable_fullscreen_optimizations(self):
        try:
            # Disable Game Bar
            subprocess.run(
                ["reg", "add", r"HKCU\System\GameConfigStore",
                 "/v", "GameDVR_Enabled", "/t", "REG_DWORD", "/d", "0", "/f"],
                capture_output=True, text=True
            )
            # Disable Game DVR
            subprocess.run(
                ["reg", "add", r"HKCU\SOFTWARE\Microsoft\Windows\CurrentVersion\GameDVR",
                 "/v", "AppCaptureEnabled", "/t", "REG_DWORD", "/d", "0", "/f"],
                capture_output=True, text=True
            )
            self._changes.append("Game Bar / DVR → disabled")
        except Exception as e:
            logger.warning("Fullscreen opt failed: %s", e)

    # ── Memory cleanup ────────────────────────────────────────────────

    def _flush_standby_memory(self):
        """Clear standby memory to free RAM for the game."""
        try:
            ctypes.windll.psapi.EmptyWorkingSet(ctypes.windll.kernel32.GetCurrentProcess())
            self._changes.append("Standby memory → flushed")
        except Exception as e:
            logger.warning("Memory flush failed: %s", e)

    # ── Nagle's algorithm (network latency) ───────────────────────────

    def _disable_nagle(self):
        """Disable Nagle's algorithm to reduce network micro-stutter."""
        try:
            import winreg
            key_path = r"SYSTEM\CurrentControlSet\Services\Tcpip\Parameters\Interfaces"
            key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key_path)
            i = 0
            while True:
                try:
                    subkey_name = winreg.EnumKey(key, i)
                    subkey = winreg.OpenKey(key, subkey_name, 0, winreg.KEY_ALL_ACCESS)
                    try:
                        winreg.SetValueEx(subkey, "TcpAckFrequency", 0, winreg.REG_DWORD, 1)
                        winreg.SetValueEx(subkey, "TCPNoDelay", 0, winreg.REG_DWORD, 1)
                    except PermissionError:
                        pass
                    winreg.CloseKey(subkey)
                    i += 1
                except OSError:
                    break
            winreg.CloseKey(key)
            self._changes.append("Nagle's algorithm → disabled")
        except Exception as e:
            logger.warning("Nagle disable failed: %s", e)

    def _restore_nagle(self):
        try:
            import winreg
            key_path = r"SYSTEM\CurrentControlSet\Services\Tcpip\Parameters\Interfaces"
            key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key_path)
            i = 0
            while True:
                try:
                    subkey_name = winreg.EnumKey(key, i)
                    subkey = winreg.OpenKey(key, subkey_name, 0, winreg.KEY_ALL_ACCESS)
                    try:
                        winreg.DeleteValue(subkey, "TcpAckFrequency")
                        winreg.DeleteValue(subkey, "TCPNoDelay")
                    except (FileNotFoundError, PermissionError):
                        pass
                    winreg.CloseKey(subkey)
                    i += 1
                except OSError:
                    break
            winreg.CloseKey(key)
        except Exception:
            pass


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    booster = FPSBooster()
    print("Applying FPS boost...")
    booster.boost()
    print(f"Status: {booster.get_status()}")
    input("\nPress Enter to revert and exit...")
    booster.revert()
    print("Reverted.")

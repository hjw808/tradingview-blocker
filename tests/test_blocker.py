"""
Comprehensive tests for TradingView Blocker application.

Tests cover:
- Time-based blocking logic (is_blocked_time)
- Status text generation (get_status_text)
- Process killing (kill_tradingview)
- Icon creation (create_icon_image)
- Monitor loop integration
- Edge cases and constants validation
"""

import sys
import os
from datetime import datetime
from unittest.mock import patch, MagicMock, PropertyMock
from zoneinfo import ZoneInfo

import pytest
from freezegun import freeze_time
from PIL import Image

# Ensure the project root is on the import path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import blocker
from blocker import (
    TradingViewBlocker,
    BLOCKED_START_HOUR,
    BLOCKED_START_MINUTE,
    BLOCKED_END_HOUR,
    BLOCKED_END_MINUTE,
    BLOCKED_PROCESSES,
    SHAME_MESSAGES,
    BRISBANE_TZ,
    CHECK_INTERVAL,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def brisbane_datetime(hour, minute=0):
    """Create a timezone-aware datetime in the Brisbane timezone.

    We use a fixed date (2025-06-15, a Sunday) so daylight-saving
    offsets are irrelevant (Brisbane does not observe DST, but this
    keeps the test self-documenting).
    """
    return datetime(2025, 6, 15, hour, minute, 0, tzinfo=BRISBANE_TZ)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def blocker_instance():
    """Return a fresh TradingViewBlocker for each test."""
    return TradingViewBlocker()


# ===================================================================
# 1. Time-based blocking logic  (is_blocked_time)
# ===================================================================

class TestIsBlockedTime:
    """Test is_blocked_time against various Brisbane times."""

    @patch("blocker.datetime")
    def test_759am_not_blocked(self, mock_dt, blocker_instance):
        """7:59 AM Brisbane -> NOT blocked (one minute before start)."""
        mock_dt.now.return_value = brisbane_datetime(7, 59)
        assert blocker_instance.is_blocked_time() is False

    @patch("blocker.datetime")
    def test_800am_is_blocked(self, mock_dt, blocker_instance):
        """8:00 AM Brisbane -> IS blocked (exact start boundary)."""
        mock_dt.now.return_value = brisbane_datetime(8, 0)
        assert blocker_instance.is_blocked_time() is True

    @patch("blocker.datetime")
    def test_noon_is_blocked(self, mock_dt, blocker_instance):
        """12:00 PM Brisbane -> IS blocked (midday)."""
        mock_dt.now.return_value = brisbane_datetime(12, 0)
        assert blocker_instance.is_blocked_time() is True

    @patch("blocker.datetime")
    def test_529pm_is_blocked(self, mock_dt, blocker_instance):
        """5:29 PM Brisbane -> IS blocked (one minute before end)."""
        mock_dt.now.return_value = brisbane_datetime(17, 29)
        assert blocker_instance.is_blocked_time() is True

    @patch("blocker.datetime")
    def test_530pm_not_blocked(self, mock_dt, blocker_instance):
        """5:30 PM Brisbane -> NOT blocked (exact end boundary)."""
        mock_dt.now.return_value = brisbane_datetime(17, 30)
        assert blocker_instance.is_blocked_time() is False

    @patch("blocker.datetime")
    def test_1159pm_not_blocked(self, mock_dt, blocker_instance):
        """11:59 PM Brisbane -> NOT blocked."""
        mock_dt.now.return_value = brisbane_datetime(23, 59)
        assert blocker_instance.is_blocked_time() is False

    @patch("blocker.datetime")
    def test_midnight_not_blocked(self, mock_dt, blocker_instance):
        """Midnight Brisbane -> NOT blocked."""
        mock_dt.now.return_value = brisbane_datetime(0, 0)
        assert blocker_instance.is_blocked_time() is False

    @patch("blocker.datetime")
    def test_3am_not_blocked(self, mock_dt, blocker_instance):
        """3:00 AM Brisbane -> NOT blocked."""
        mock_dt.now.return_value = brisbane_datetime(3, 0)
        assert blocker_instance.is_blocked_time() is False

    @patch("blocker.datetime")
    def test_801am_is_blocked(self, mock_dt, blocker_instance):
        """8:01 AM Brisbane -> IS blocked (just inside)."""
        mock_dt.now.return_value = brisbane_datetime(8, 1)
        assert blocker_instance.is_blocked_time() is True

    @patch("blocker.datetime")
    def test_531pm_not_blocked(self, mock_dt, blocker_instance):
        """5:31 PM Brisbane -> NOT blocked (just outside)."""
        mock_dt.now.return_value = brisbane_datetime(17, 31)
        assert blocker_instance.is_blocked_time() is False

    @patch("blocker.datetime")
    def test_6pm_not_blocked(self, mock_dt, blocker_instance):
        """6:00 PM Brisbane -> NOT blocked (evening)."""
        mock_dt.now.return_value = brisbane_datetime(18, 0)
        assert blocker_instance.is_blocked_time() is False


# ===================================================================
# 2. Status text  (get_status_text)
# ===================================================================

class TestGetStatusText:
    """Test get_status_text output during blocked and allowed periods."""

    @patch("blocker.datetime")
    def test_blocked_status_text(self, mock_dt, blocker_instance):
        """During blocked hours the status should start with 'BLOCKING'."""
        mock_dt.now.return_value = brisbane_datetime(10, 30)
        # We also need strftime to work on the mock return value,
        # but brisbane_datetime returns a real datetime, so strftime works.
        status = blocker_instance.get_status_text()
        assert status.startswith("BLOCKING")
        assert "Brisbane:" in status

    @patch("blocker.datetime")
    def test_allowed_status_text(self, mock_dt, blocker_instance):
        """During allowed hours the status should start with 'Allowed'."""
        mock_dt.now.return_value = brisbane_datetime(20, 0)
        status = blocker_instance.get_status_text()
        assert status.startswith("Allowed")
        assert "Brisbane:" in status

    @patch("blocker.datetime")
    def test_status_contains_time_format(self, mock_dt, blocker_instance):
        """Status should include time in 'HH:MM AM/PM' format."""
        mock_dt.now.return_value = brisbane_datetime(14, 5)
        status = blocker_instance.get_status_text()
        # 14:05 -> "02:05 PM"
        assert "02:05 PM" in status

    @patch("blocker.datetime")
    def test_status_morning_time_format(self, mock_dt, blocker_instance):
        """Morning time should use AM."""
        mock_dt.now.return_value = brisbane_datetime(9, 15)
        status = blocker_instance.get_status_text()
        assert "09:15 AM" in status

    @patch("blocker.datetime")
    def test_status_exact_format_blocked(self, mock_dt, blocker_instance):
        """Verify exact format: 'BLOCKING (Brisbane: HH:MM AM/PM)'."""
        mock_dt.now.return_value = brisbane_datetime(12, 0)
        status = blocker_instance.get_status_text()
        assert status == "BLOCKING (Brisbane: 12:00 PM)"

    @patch("blocker.datetime")
    def test_status_exact_format_allowed(self, mock_dt, blocker_instance):
        """Verify exact format: 'Allowed (Brisbane: HH:MM AM/PM)'."""
        mock_dt.now.return_value = brisbane_datetime(20, 0)
        status = blocker_instance.get_status_text()
        assert status == "Allowed (Brisbane: 08:00 PM)"


# ===================================================================
# 3. Process killing  (kill_tradingview)
# ===================================================================

def _make_fake_proc(name, pid=1234):
    """Create a mock psutil.Process with the given name and pid."""
    proc = MagicMock()
    proc.info = {"name": name, "pid": pid}
    proc.kill = MagicMock()
    return proc


class TestKillTradingView:
    """Test kill_tradingview with mocked psutil."""

    @patch("blocker.psutil.process_iter")
    def test_kills_tradingview_exe(self, mock_iter, blocker_instance):
        """tradingview.exe should be killed."""
        fake = _make_fake_proc("tradingview.exe", 100)
        mock_iter.return_value = [fake]

        with patch.object(blocker_instance, "show_shame_popup"):
            blocker_instance.kill_tradingview()

        fake.kill.assert_called_once()
        assert blocker_instance.blocked_count == 1

    @patch("blocker.psutil.process_iter")
    def test_kills_tradingview_case_insensitive(self, mock_iter, blocker_instance):
        """TradingView.exe (mixed case) should also be killed."""
        fake = _make_fake_proc("TradingView.exe", 101)
        mock_iter.return_value = [fake]

        with patch.object(blocker_instance, "show_shame_popup"):
            blocker_instance.kill_tradingview()

        fake.kill.assert_called_once()
        assert blocker_instance.blocked_count == 1

    @patch("blocker.psutil.process_iter")
    def test_kills_tradingview_all_upper(self, mock_iter, blocker_instance):
        """TRADINGVIEW.EXE (all caps) should be killed due to lower() comparison."""
        fake = _make_fake_proc("TRADINGVIEW.EXE", 102)
        mock_iter.return_value = [fake]

        with patch.object(blocker_instance, "show_shame_popup"):
            blocker_instance.kill_tradingview()

        fake.kill.assert_called_once()
        assert blocker_instance.blocked_count == 1

    @patch("blocker.psutil.process_iter")
    def test_does_not_kill_other_processes(self, mock_iter, blocker_instance):
        """Non-TradingView processes must NOT be killed."""
        chrome = _make_fake_proc("chrome.exe", 200)
        notepad = _make_fake_proc("notepad.exe", 201)
        mock_iter.return_value = [chrome, notepad]

        blocker_instance.kill_tradingview()

        chrome.kill.assert_not_called()
        notepad.kill.assert_not_called()
        assert blocker_instance.blocked_count == 0

    @patch("blocker.psutil.process_iter")
    def test_blocked_count_increments(self, mock_iter, blocker_instance):
        """Blocked count should increment for each killed process."""
        procs = [_make_fake_proc("tradingview.exe", pid) for pid in range(3)]
        mock_iter.return_value = procs

        with patch.object(blocker_instance, "show_shame_popup"):
            blocker_instance.kill_tradingview()

        for p in procs:
            p.kill.assert_called_once()
        assert blocker_instance.blocked_count == 3

    @patch("blocker.psutil.process_iter")
    def test_handles_no_such_process(self, mock_iter, blocker_instance):
        """NoSuchProcess should be silently caught."""
        import psutil as _psutil

        fake = _make_fake_proc("tradingview.exe", 300)
        # Accessing proc.info raises NoSuchProcess
        type(fake).info = PropertyMock(side_effect=_psutil.NoSuchProcess(300))
        mock_iter.return_value = [fake]

        # Should not raise
        blocker_instance.kill_tradingview()
        assert blocker_instance.blocked_count == 0

    @patch("blocker.psutil.process_iter")
    def test_handles_access_denied(self, mock_iter, blocker_instance):
        """AccessDenied should be silently caught."""
        import psutil as _psutil

        fake = _make_fake_proc("tradingview.exe", 301)
        fake.kill.side_effect = _psutil.AccessDenied(301)
        mock_iter.return_value = [fake]

        with patch.object(blocker_instance, "show_shame_popup"):
            # The exception is raised during kill(), after the name
            # check succeeds; the except clause should catch it.
            blocker_instance.kill_tradingview()

        # blocked_count would have incremented before kill() is called?
        # No -- looking at the source, proc.kill() is called first,
        # then blocked_count increments.  So if kill() raises, count
        # stays at 0.  Wait -- let me re-read the source...
        #
        # Source order:
        #   proc.kill()              <- raises AccessDenied
        #   self.blocked_count += 1  <- NOT reached
        #
        # Actually looking again at the source:
        #   proc.kill()
        #   self.blocked_count += 1
        # So AccessDenied from kill() means count does NOT increment.
        # But the except catches it silently. No crash.
        assert blocker_instance.blocked_count == 0

    @patch("blocker.psutil.process_iter")
    def test_handles_zombie_process(self, mock_iter, blocker_instance):
        """ZombieProcess should be silently caught."""
        import psutil as _psutil

        fake = _make_fake_proc("tradingview.exe", 302)
        fake.kill.side_effect = _psutil.ZombieProcess(302)
        mock_iter.return_value = [fake]

        with patch.object(blocker_instance, "show_shame_popup"):
            blocker_instance.kill_tradingview()

        # kill() raised, so blocked_count should NOT have incremented.
        assert blocker_instance.blocked_count == 0

    @patch("blocker.psutil.process_iter")
    def test_empty_process_list(self, mock_iter, blocker_instance):
        """Empty process list should be handled gracefully."""
        mock_iter.return_value = []
        blocker_instance.kill_tradingview()
        assert blocker_instance.blocked_count == 0

    @patch("blocker.psutil.process_iter")
    def test_multiple_tradingview_among_others(self, mock_iter, blocker_instance):
        """Only TradingView processes should be killed when mixed with others."""
        chrome = _make_fake_proc("chrome.exe", 400)
        tv1 = _make_fake_proc("tradingview.exe", 401)
        explorer = _make_fake_proc("explorer.exe", 402)
        tv2 = _make_fake_proc("TradingView.exe", 403)
        mock_iter.return_value = [chrome, tv1, explorer, tv2]

        with patch.object(blocker_instance, "show_shame_popup"):
            blocker_instance.kill_tradingview()

        chrome.kill.assert_not_called()
        explorer.kill.assert_not_called()
        tv1.kill.assert_called_once()
        tv2.kill.assert_called_once()
        assert blocker_instance.blocked_count == 2

    @patch("blocker.psutil.process_iter")
    def test_proc_name_none_is_skipped(self, mock_iter, blocker_instance):
        """A process whose name is None should be safely skipped."""
        fake = MagicMock()
        fake.info = {"name": None, "pid": 500}
        mock_iter.return_value = [fake]

        blocker_instance.kill_tradingview()
        fake.kill.assert_not_called()
        assert blocker_instance.blocked_count == 0

    @patch("blocker.psutil.process_iter")
    def test_show_shame_popup_called_on_kill(self, mock_iter, blocker_instance):
        """show_shame_popup should be invoked after a successful kill."""
        fake = _make_fake_proc("tradingview.exe", 600)
        mock_iter.return_value = [fake]

        with patch.object(blocker_instance, "show_shame_popup") as mock_popup:
            blocker_instance.kill_tradingview()
            mock_popup.assert_called_once()


# ===================================================================
# 4. Icon creation  (create_icon_image)
# ===================================================================

class TestCreateIconImage:
    """Test create_icon_image produces correct PIL images."""

    def test_blocking_image_is_64x64(self, blocker_instance):
        img = blocker_instance.create_icon_image(blocking=True)
        assert img.size == (64, 64)

    def test_allowed_image_is_64x64(self, blocker_instance):
        img = blocker_instance.create_icon_image(blocking=False)
        assert img.size == (64, 64)

    def test_blocking_image_mode_rgba(self, blocker_instance):
        img = blocker_instance.create_icon_image(blocking=True)
        assert img.mode == "RGBA"

    def test_allowed_image_mode_rgba(self, blocker_instance):
        img = blocker_instance.create_icon_image(blocking=False)
        assert img.mode == "RGBA"

    def test_blocking_and_allowed_images_differ(self, blocker_instance):
        """Red (blocking) and green (allowed) icons must be visually different."""
        img_block = blocker_instance.create_icon_image(blocking=True)
        img_allow = blocker_instance.create_icon_image(blocking=False)
        assert img_block.tobytes() != img_allow.tobytes()

    def test_blocking_image_is_pil_image(self, blocker_instance):
        img = blocker_instance.create_icon_image(blocking=True)
        assert isinstance(img, Image.Image)

    def test_allowed_image_is_pil_image(self, blocker_instance):
        img = blocker_instance.create_icon_image(blocking=False)
        assert isinstance(img, Image.Image)

    def test_blocking_image_has_red_pixels(self, blocker_instance):
        """The blocking icon should contain red-ish pixels (from the circle)."""
        img = blocker_instance.create_icon_image(blocking=True)
        pixels = list(img.getdata())
        # #e74c3c -> (231, 76, 60)  -- look for pixels with high R, low G
        red_pixels = [p for p in pixels if p[0] > 200 and p[1] < 100 and p[3] > 0]
        assert len(red_pixels) > 0, "Expected red pixels in blocking icon"

    def test_allowed_image_has_green_pixels(self, blocker_instance):
        """The allowed icon should contain green-ish pixels (from the circle)."""
        img = blocker_instance.create_icon_image(blocking=False)
        pixels = list(img.getdata())
        # #27ae60 -> (39, 174, 96)  -- look for pixels with high G
        green_pixels = [p for p in pixels if p[1] > 150 and p[0] < 80 and p[3] > 0]
        assert len(green_pixels) > 0, "Expected green pixels in allowed icon"


# ===================================================================
# 5. Integration-style tests  (monitor_loop)
# ===================================================================

class TestMonitorLoop:
    """Test the monitor_loop integration with time and process killing."""

    @patch("blocker.time.sleep", side_effect=StopIteration)
    @patch("blocker.datetime")
    def test_calls_kill_during_blocked_hours(self, mock_dt, mock_sleep, blocker_instance):
        """monitor_loop should call kill_tradingview when time is blocked."""
        mock_dt.now.return_value = brisbane_datetime(10, 0)

        with patch.object(blocker_instance, "kill_tradingview") as mock_kill:
            with pytest.raises(StopIteration):
                blocker_instance.monitor_loop()
            mock_kill.assert_called_once()

    @patch("blocker.time.sleep", side_effect=StopIteration)
    @patch("blocker.datetime")
    def test_does_not_call_kill_outside_blocked_hours(self, mock_dt, mock_sleep, blocker_instance):
        """monitor_loop should NOT call kill_tradingview when time is allowed."""
        mock_dt.now.return_value = brisbane_datetime(20, 0)

        with patch.object(blocker_instance, "kill_tradingview") as mock_kill:
            with pytest.raises(StopIteration):
                blocker_instance.monitor_loop()
            mock_kill.assert_not_called()

    @patch("blocker.time.sleep")
    @patch("blocker.datetime")
    def test_loop_respects_running_flag(self, mock_dt, mock_sleep, blocker_instance):
        """Setting running=False should cause the loop to exit."""
        mock_dt.now.return_value = brisbane_datetime(10, 0)
        blocker_instance.running = False

        with patch.object(blocker_instance, "kill_tradingview") as mock_kill:
            blocker_instance.monitor_loop()  # Should return immediately
            mock_kill.assert_not_called()

    @patch("blocker.time.sleep")
    @patch("blocker.datetime")
    def test_loop_sleeps_with_check_interval(self, mock_dt, mock_sleep, blocker_instance):
        """monitor_loop should sleep for CHECK_INTERVAL seconds."""
        mock_dt.now.return_value = brisbane_datetime(10, 0)
        # Let it run one iteration then stop
        mock_sleep.side_effect = [None, StopIteration]

        with patch.object(blocker_instance, "kill_tradingview"):
            with pytest.raises(StopIteration):
                blocker_instance.monitor_loop()

        # First call should be with CHECK_INTERVAL
        mock_sleep.assert_any_call(CHECK_INTERVAL)


# ===================================================================
# 6. Edge cases and constants validation
# ===================================================================

class TestConstants:
    """Validate module-level constants."""

    def test_shame_messages_not_empty(self):
        assert len(SHAME_MESSAGES) > 0

    def test_blocked_processes_not_empty(self):
        assert len(BLOCKED_PROCESSES) > 0

    def test_blocked_processes_contains_tradingview(self):
        lower_names = [p.lower() for p in BLOCKED_PROCESSES]
        assert "tradingview.exe" in lower_names

    def test_start_before_end(self):
        """Blocked start time must be before blocked end time."""
        start = BLOCKED_START_HOUR * 60 + BLOCKED_START_MINUTE
        end = BLOCKED_END_HOUR * 60 + BLOCKED_END_MINUTE
        assert start < end

    def test_start_hour_valid(self):
        assert 0 <= BLOCKED_START_HOUR <= 23

    def test_start_minute_valid(self):
        assert 0 <= BLOCKED_START_MINUTE <= 59

    def test_end_hour_valid(self):
        assert 0 <= BLOCKED_END_HOUR <= 23

    def test_end_minute_valid(self):
        assert 0 <= BLOCKED_END_MINUTE <= 59

    def test_check_interval_positive(self):
        assert CHECK_INTERVAL > 0

    def test_brisbane_tz_is_correct(self):
        assert str(BRISBANE_TZ) == "Australia/Brisbane"

    def test_shame_messages_are_strings(self):
        for msg in SHAME_MESSAGES:
            assert isinstance(msg, str)
            assert len(msg) > 0

    def test_blocked_processes_are_strings(self):
        for p in BLOCKED_PROCESSES:
            assert isinstance(p, str)
            assert p.lower().endswith(".exe")


class TestBlockerInitialization:
    """Test TradingViewBlocker __init__ defaults."""

    def test_running_default_true(self):
        b = TradingViewBlocker()
        assert b.running is True

    def test_icon_default_none(self):
        b = TradingViewBlocker()
        assert b.icon is None

    def test_blocked_count_default_zero(self):
        b = TradingViewBlocker()
        assert b.blocked_count == 0


class TestOnQuit:
    """Test the on_quit handler."""

    def test_on_quit_sets_running_false(self, blocker_instance):
        mock_icon = MagicMock()
        blocker_instance.on_quit(mock_icon, None)
        assert blocker_instance.running is False

    def test_on_quit_stops_icon(self, blocker_instance):
        mock_icon = MagicMock()
        blocker_instance.on_quit(mock_icon, None)
        mock_icon.stop.assert_called_once()


class TestShowShamePopup:
    """Test show_shame_popup with mocked tkinter."""

    @patch("blocker.threading.Thread")
    def test_popup_launches_thread(self, mock_thread_cls, blocker_instance):
        """show_shame_popup should start a daemon thread."""
        mock_thread_instance = MagicMock()
        mock_thread_cls.return_value = mock_thread_instance

        blocker_instance.show_shame_popup()

        mock_thread_cls.assert_called_once()
        _, kwargs = mock_thread_cls.call_args
        assert kwargs.get("daemon") is True
        mock_thread_instance.start.assert_called_once()

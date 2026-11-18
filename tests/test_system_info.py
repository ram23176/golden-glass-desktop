"""সিস্টেম তথ্য সংগ্রহের টেস্ট (আসল কম্পিউটারের তথ্য দিয়ে)।"""

from app.services.system_info_service import SystemInfoService, format_speed


def test_snapshot_values_are_sane():
    snap = SystemInfoService().snapshot()
    assert 0 <= snap.cpu_percent <= 100
    assert snap.cpu_cores >= 1
    assert 0 < snap.ram_percent <= 100
    assert snap.ram_total_gb > 0
    assert 0 <= snap.disk_percent <= 100
    assert snap.disk_total_gb > 0
    if snap.has_battery:
        assert 0 <= snap.battery_percent <= 100
    assert snap.net_down_bps >= 0 and snap.net_up_bps >= 0


def test_format_speed():
    assert format_speed(0) == "0 B/s"
    assert format_speed(512) == "512 B/s"
    assert format_speed(2048) == "2.0 KB/s"
    assert format_speed(5 * 1024 * 1024) == "5.0 MB/s"

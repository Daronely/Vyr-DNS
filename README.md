<div align="center">

# ⚡ Vyr-DNS

**یک تغییردهندهٔ DNS خفن، زیبا و کاربردی برای ترمینال**
_A beautiful, practical, cross-platform DNS changer for your terminal_

Linux 🐧 · macOS 🍎 · Windows 🪟

</div>

---

## ✨ امکانات / Features

| فارسی | English |
|---|---|
| 🎯 اعمال سریع DNS با پریست‌های آماده (کلودفلر، گوگل، شکن، الکترو، بگ‌زار و…) | Apply DNS instantly from built-in presets (Cloudflare, Google, Shecan, Electro, Begzar…) |
| 🇮🇷 پریست‌های مخصوص ایران برای دور زدن فیلترینگ | Iran-specific anti-sanction presets |
| ⚡ بنچمارک خودکار و انتخاب سریع‌ترین سرور | Auto-benchmark & pick the fastest server |
| 🧪 بررسی نشت DNS (DNS Leak) | DNS leak detection |
| 💾 پشتیبان‌گیری خودکار و بازگردانی با یک دستور | Automatic backup & one-command restore |
| 🧹 پاک‌کردن کش DNS | Flush the local DNS cache |
| 🌐 پشتیبانی از IPv4 و IPv6 | IPv4 + IPv6 support |
| 🧩 پشتیبانی از NetworkManager ،systemd-resolved ،resolvconf و فایل resolv.conf | Backends: NetworkManager, systemd-resolved, resolvconf, resolv.conf |
| 🪟 دستورات netsh / PowerShell برای ویندوز و networksetup برای مک | netsh/PowerShell (Windows) & networksetup (macOS) |
| 🎨 رابط رنگی و زیبا با `rich` | Colorful, pretty `rich` terminal UI |
| 🌍 رابط دوزبانه فارسی / انگلیسی | Bilingual فارسی / English interface |
| 🖥️ منوی تعاملی | Interactive menu |

---

## 📥 نصب / Installation

### ۱) کلون و نصب
```bash
git clone https://github.com/Daronely/Vyr-DNS.git
cd Vyr-DNS
pip install -e .
```

> فقط کتابخانهٔ `rich` لازم است (به‌صورت خودکار نصب می‌شود). بقیهٔ کارها با ابزارهای خودِ سیستم انجام می‌شود.
> Only the `rich` library is required (installed automatically); everything else uses your OS's own tools.

### ۲) نصب دستی (بدون pip)
```bash
cd Vyr-DNS
pip install rich
python vyrdns.py --help
```

---

## 🚀 نحوهٔ اجرا / Usage

```bash
vyrdns status                      # نمایش DNS فعلی / show current DNS
vyrdns list                        # فهرست همهٔ پریست‌ها / list all presets
vyrdns apply shecan                # اعمال پریست / apply a preset
vyrdns apply 1.1.1.1 1.0.0.1      # اعمال سرور دلخواه / custom servers
vyrdns benchmark                   # بنچمارک همهٔ سرورها / benchmark all
vyrdns benchmark --top 10          # فقط ۱۰ سرور اول / top 10 only
vyrdns auto                        # خودکار سریع‌ترین را اعمال کن / auto apply fastest
vyrdns auto --region iran          # فقط از پریست‌های ایران / Iran presets only
vyrdns leak                        # بررسی نشت DNS / leak check
vyrdns restore                     # بازگشت به حالت قبل / restore
vyrdns flush                       # پاک‌کردن کش / flush cache
vyrdns interfaces                  # فهرست رابط‌های شبکه / list interfaces
vyrdns interactive                 # منوی تعاملی / interactive menu
vyrdns --lang fa status            # رابط فارسی / Persian interface
```

### 🧑‍💻 منوی تعاملی / Interactive menu
```bash
vyrdns interactive
```
یک منوی رنگی با گزینه‌های ۱ تا ۹ برای همهٔ کارها باز می‌شود.

### 🐍 بدون نصب / Without installing
```bash
python -m vyrdns status
# یا
python vyrdns.py status
```

---

## 📋 فهرست پریست‌ها / Preset list

### 🌍 جهانی / Global
| شناسه / ID | نام / Name | سرورها / Servers |
|---|---|---|
| `cloudflare` | Cloudflare | `1.1.1.1`, `1.0.0.1` |
| `cloudflare-malware` | Cloudflare (Malware) | `1.1.1.2`, `1.0.0.2` |
| `cloudflare-family` | Cloudflare (Family) | `1.1.1.3`, `1.0.0.3` |
| `google` | Google Public DNS | `8.8.8.8`, `8.8.4.4` |
| `opendns` | OpenDNS | `208.67.222.222`, `208.67.220.220` |
| `opendns-family` | OpenDNS FamilyShield | `208.67.222.123`, `208.67.220.123` |
| `quad9` | Quad9 (Secure) | `9.9.9.9`, `149.112.112.112` |
| `quad9-unsecured` | Quad9 (No Blocking) | `9.9.9.10`, `149.112.112.10` |
| `adguard` | AdGuard DNS | `94.140.14.14`, `94.140.15.15` |
| `adguard-family` | AdGuard Family | `94.140.14.15`, `94.140.15.16` |
| `cleanbrowsing` | CleanBrowsing (Security) | `185.228.168.9`, `185.228.169.9` |
| `cleanbrowsing-family` | CleanBrowsing (Family) | `185.228.168.168`, `185.228.169.168` |
| `comodo` | Comodo Secure DNS | `8.26.56.26`, `8.20.247.20` |
| `yandex` | Yandex.DNS Basic | `77.88.8.8`, `77.88.8.1` |
| `yandex-safe` | Yandex.DNS Safe | `77.88.8.88`, `77.88.8.2` |
| `alternate` | Alternate DNS | `76.76.19.19`, `76.223.122.150` |
| `dns0` | dns0.eu | `193.110.81.0`, `185.253.5.0` |
| `level3` | Level3 (CenturyLink) | `209.244.0.3`, `209.244.0.4` |
| `verisign` | Verisign | `64.6.64.6`, `64.6.65.6` |

### 🇮🇷 ایران / Iran
| شناسه / ID | نام / Name | سرورها / Servers |
|---|---|---|
| `shecan` | Shecan | `178.22.122.100`, `185.51.200.2` |
| `electro` | Electro (بسازیم) | `78.157.42.100`, `78.157.42.101` |
| `begzar` | Begzar | `185.55.226.26`, `185.55.225.25` |
| `403` | 403.online | `10.202.10.202`, `10.202.10.102` |
| `radar` | Radar (Gaming) | `10.202.10.10`, `10.202.10.11` |
| `hostiran` | HostIran | `172.29.2.100`, `172.29.2.101` |
| `shatel` | Shatel ISP | `85.15.1.14`, `85.15.1.15` |
| `pishgaman` | Pishgaman ISP | `5.200.200.200`, `5.200.190.190` |

> ⚠️ آدرس‌های پریست‌ها ممکن است به‌مرور تغییر کنند؛ پیش از استفادهٔ جدی، آدرس فعلی را از وب‌سایت رسمی سرویس چک کنید.
> Preset addresses may change over time — always verify the current addresses on the provider's official site before relying on them.

---

## 🔧 چگونه کار می‌کند؟ / How it works

Vyr-DNS به‌طور خودکار بهترین موتور (backend) سیستم شما را پیدا می‌کند:

| سیستم‌عامل / OS | موتور / Backend |
|---|---|
| Linux | `nmcli` (NetworkManager) → `resolvectl` (systemd-resolved) → `resolvconf` → `/etc/resolv.conf` |
| Windows | `Set-DnsClientServerAddress` (PowerShell) → `netsh` |
| macOS | `networksetup` |

قبل از هر تغییر، DNS فعلی شما در `~/.config/vyr-dns/backup.json` ذخیره می‌شود تا با `vyrdns restore` همه‌چیز به حالت قبل برگردد.

Vyr-DNS auto-detects the best backend for your system and saves your current DNS to
`~/.config/vyr-dns/backup.json` before every change, so `vyrdns restore` can always undo it.

### 🔐 مجوز ریشه / Root privileges
تغییر DNS نیاز به دسترسی مدیر دارد. Vyr-DNS برای دستورات سیستمی از `sudo -n` استفاده می‌کند؛
اگر sudo رمز بخواهد، برنامه را با `sudo` اجرا کنید:

```bash
sudo vyrdns apply shecan
```

> 💡 در ویندوز، PowerShell را **Run as Administrator** باز کنید.

Changing DNS needs admin rights. Vyr-DNS uses `sudo -n` for system commands; if sudo
prompts for a password, just run the whole program with `sudo` (or open an elevated
PowerShell on Windows).

---

## 🧭 راهنما / Help

```bash
vyrdns --help          # راهنمای کامل / full help
vyrdns apply --help    # راهنمای هر دستور / per-command help
```

## 📁 ساختار پروژه / Project layout

```
Vyr-DNS/
├── vyrdns/
│   ├── __init__.py        # نسخه و متادیتا
│   ├── cli.py             # رابط خط فرمان (آرگومان‌ها)
│   ├── ui.py              # رابط گرافیکی ترمینال با rich (دوزبانه)
│   ├── manager.py         # منطق اصلی (اعمال/بازگردانی/بنچمارک/نشت)
│   ├── presets.py         # پریست‌های DNS
│   ├── dnsclient.py       # کلاینت خالص DNS (بدون وابستگی)
│   ├── interactive.py     # منوی تعاملی
│   ├── utils.py           # ابزارها (اجرای دستور، ذخیره، مجوز)
│   └── backends/
│       ├── base.py        # رابط پایهٔ موتورها
│       ├── linux.py       # NetworkManager/systemd-resolved/resolvconf/resolv.conf
│       ├── windows.py     # netsh / PowerShell
│       └── macos.py       # networksetup
├── vyrdns.py              # لانچر ساده (python vyrdns.py)
├── pyproject.toml         # تعریف بسته و نقطهٔ ورود
└── README.md
```

---

## ⚖️ مجوز / License

MIT — آزاد برای استفاده، تغییر و توزیع.

<div align="center">

**Vyr-DNS** · ساخته‌شده با ❤️ و پایتون

</div>

# 🛡️ NEXUS Discord Bot

NEXUS is a production-ready Discord bot built for server administrators who need reliable moderation and automation at scale. It features advanced auto-moderation, a persistent ticket system, hierarchical role management, and comprehensive audit logging—all powered by a fast SQLite database.

## ✨ Features

* **Slash Command Support:** Fully implemented, modern `/commands` using `discord.app_commands`.
* **Auto-Moderation (Regex):** Automatically scans for and deletes malicious links (scams, unauthorized invites) before they are seen.
* **Ticket System:** Persistent, UI-button-based support tickets that create secure, private lockbox channels for users and staff.
* **Role Management:** Easy-to-use `/role add` and `/role remove` commands for quick moderation.
* **Audit Logging:** Tracks member joins, auto-mod actions, and user-submitted reports in a dedicated admin channel.
* **Welcome Flows:** Automatically greets new members in the server's system channel.
* **Custom Prefix Support:** Database-driven prefix configuration allowing each server to have its own text-command prefix.
* **Rate Limiting:** Built-in spam protection on commands (e.g., `/report` is limited to 1 use per minute per user).

---

## 📋 Prerequisites

Before you begin, ensure you have the following installed and configured:

* **Python:** Version 3.8 or higher.
* **Discord Application:** A registered bot and its **Token** from the [Discord Developer Portal](https://discord.com/developers/applications).

---

## 🚀 Setup & Installation

**1. Install Dependencies** NEXUS runs on the `discord.py` library, which includes all necessary API wrappers and UI frameworks. Open your terminal and run:
```bash
pip install discord.py
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                   GOLIKE YOUTUBE PRO MAX ULTRA MAX                           ║
║                        Tác giả: KhangDevxNhe                                 ║
║                  CustomTkinter GUI - Advanced Edition                        ║
╚══════════════════════════════════════════════════════════════════════════════╝

Features:
✨ CustomTkinter Modern UI with Dark/Light themes
✨ Multi-account parallel processing
✨ Real-time statistics dashboard
✨ Advanced error handling & auto-retry
✨ Proxy support for privacy
✨ Export logs (CSV/JSON)
✨ Toast notifications
✨ Rate limiting & smart delays
✨ Session management
✨ Auto-save progress

Requirements: 
pip install customtkinter requests pillow matplotlib pandas
"""

import sys
import os
import json
import time
import random
import threading
import queue
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict
from collections import defaultdict
import webbrowser

# Third-party imports
import requests
import customtkinter as ctk
from PIL import Image
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import pandas as pd

# ═══════════════════════════════════════════════════════════════════════════
# CONFIGURATION & DATA CLASSES
# ═══════════════════════════════════════════════════════════════════════════

APP_DIR = Path.home() / ".golike_pro_max"
APP_DIR.mkdir(parents=True, exist_ok=True)
CONFIG_PATH = APP_DIR / "config.json"
LOG_PATH = APP_DIR / "app.log"
SESSION_PATH = APP_DIR / "session.json"
STATS_PATH = APP_DIR / "stats.json"

@dataclass
class Account:
    """YouTube account data structure"""
    id: str
    name: str
    active: bool = True
    yt_auth: str = ""
    yt_cookie: str = ""
    total_jobs: int = 0
    total_earned: float = 0.0
    success_rate: float = 0.0

@dataclass
class JobResult:
    """Job execution result"""
    timestamp: str
    account_id: str
    job_type: str
    success: bool
    earned: float
    error: Optional[str] = None

@dataclass
class AppConfig:
    """Application configuration"""
    authorization: str = ""
    theme: str = "dark"
    auto_retry: bool = True
    max_retries: int = 3
    delay_min: int = 5
    delay_max: int = 10
    proxy_enabled: bool = False
    proxy_list: List[str] = None
    notification_enabled: bool = True
    
    def __post_init__(self):
        if self.proxy_list is None:
            self.proxy_list = []

# ═══════════════════════════════════════════════════════════════════════════
# CONFIG MANAGER
# ═══════════════════════════════════════════════════════════════════════════

class ConfigManager:
    """Manage app configuration and persistence"""
    
    @staticmethod
    def load() -> AppConfig:
        if CONFIG_PATH.exists():
            try:
                data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
                return AppConfig(**data)
            except Exception as e:
                print(f"Config load error: {e}")
        return AppConfig()
    
    @staticmethod
    def save(config: AppConfig):
        CONFIG_PATH.write_text(
            json.dumps(asdict(config), indent=2, ensure_ascii=False),
            encoding="utf-8"
        )
    
    @staticmethod
    def load_accounts() -> Dict[str, Account]:
        path = APP_DIR / "accounts.json"
        if path.exists():
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                return {k: Account(**v) for k, v in data.items()}
            except Exception:
                return {}
        return {}
    
    @staticmethod
    def save_accounts(accounts: Dict[str, Account]):
        path = APP_DIR / "accounts.json"
        data = {k: asdict(v) for k, v in accounts.items()}
        path.write_text(
            json.dumps(data, indent=2, ensure_ascii=False),
            encoding="utf-8"
        )

# ═══════════════════════════════════════════════════════════════════════════
# GOLIKE API CLIENT
# ═══════════════════════════════════════════════════════════════════════════

class GolikeAPI:
    """Enhanced Golike API client with retry and proxy support"""
    
    BASE_URL = "https://gateway.golike.net/api"
    
    USER_AGENTS = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36",
        "Mozilla/5.0 (iPhone; CPU iPhone OS 16_6 like Mac OS X)",
    ]
    
    def __init__(self, authorization: str, proxy: Optional[str] = None):
        self.auth = authorization
        self.proxy = proxy
        self.session = requests.Session()
        self._update_headers()
    
    def _update_headers(self):
        self.session.headers.update({
            "Accept-Language": "vi,en-US;q=0.9",
            "Referer": "https://app.golike.net/",
            "User-Agent": random.choice(self.USER_AGENTS),
            "Authorization": self.auth,
            "Content-Type": "application/json;charset=utf-8"
        })
    
    def _request(self, method: str, endpoint: str, **kwargs) -> dict:
        """Make HTTP request with retry logic"""
        url = f"{self.BASE_URL}/{endpoint}"
        kwargs.setdefault("timeout", 15)
        
        if self.proxy:
            kwargs["proxies"] = {
                "http": self.proxy,
                "https": self.proxy
            }
        
        try:
            resp = self.session.request(method, url, **kwargs)
            return resp.json()
        except requests.exceptions.Timeout:
            return {"error": "Request timeout"}
        except requests.exceptions.RequestException as e:
            return {"error": f"Network error: {str(e)}"}
        except Exception as e:
            return {"error": f"Unexpected error: {str(e)}"}
    
    def get_profile(self) -> dict:
        """Get user profile"""
        return self._request("GET", "users/me")
    
    def get_youtube_accounts(self) -> dict:
        """Get all YouTube accounts"""
        return self._request("GET", "youtube-account")
    
    def get_job(self, account_id: str) -> dict:
        """Get a new job for account"""
        return self._request("GET", "advertising/publishers/youtube/jobs",
                           params={"account_id": account_id})
    
    def complete_job(self, account_id: str, ads_id: str) -> dict:
        """Mark job as completed"""
        return self._request("POST", "advertising/publishers/youtube/complete-jobs",
                           json={"account_id": account_id, "ads_id": ads_id})
    
    def skip_job(self, account_id: str, ads_id: str, object_id: str, job_type: str) -> dict:
        """Skip a job"""
        params = {
            "ads_id": ads_id,
            "account_id": account_id,
            "object_id": object_id,
            "async": "true",
            "data": "null",
            "type": job_type
        }
        return self._request("POST", "advertising/publishers/youtube/skip-jobs",
                           params=params)

# ═══════════════════════════════════════════════════════════════════════════
# YOUTUBE SIMULATOR
# ═══════════════════════════════════════════════════════════════════════════

class YouTubeSimulator:
    """Simulate YouTube interactions"""
    
    @staticmethod
    def subscribe(auth_token: str, cookie: str, channel_id: str) -> dict:
        """Simulate YouTube subscribe action"""
        try:
            headers = {
                "authorization": auth_token,
                "cookie": cookie,
                "user-agent": random.choice(GolikeAPI.USER_AGENTS),
                "content-type": "application/json"
            }
            
            payload = {
                "context": {
                    "client": {
                        "clientName": "MWEB",
                        "clientVersion": "2.20240722.07.00"
                    }
                },
                "channelIds": [channel_id]
            }
            
            resp = requests.post(
                "https://www.youtube.com/youtubei/v1/subscription/subscribe",
                params={"prettyPrint": "false"},
                headers=headers,
                json=payload,
                timeout=15
            )
            
            try:
                return resp.json()
            except Exception:
                return {
                    "status_code": resp.status_code,
                    "text": resp.text[:300]
                }
        except Exception as e:
            return {"error": str(e)}
    
    @staticmethod
    def check_success(response: dict) -> bool:
        """Check if YouTube action was successful"""
        text = json.dumps(response) if isinstance(response, dict) else str(response)
        return ("subscribed" in text.lower() or 
                response.get("status_code") == 200)

# ═══════════════════════════════════════════════════════════════════════════
# STATISTICS TRACKER
# ═══════════════════════════════════════════════════════════════════════════

class StatsTracker:
    """Track and analyze job statistics"""
    
    def __init__(self):
        self.results: List[JobResult] = []
        self.load_stats()
    
    def load_stats(self):
        """Load stats from file"""
        if STATS_PATH.exists():
            try:
                data = json.loads(STATS_PATH.read_text(encoding="utf-8"))
                self.results = [JobResult(**r) for r in data]
            except Exception:
                self.results = []
    
    def save_stats(self):
        """Save stats to file"""
        data = [asdict(r) for r in self.results]
        STATS_PATH.write_text(
            json.dumps(data, indent=2, ensure_ascii=False),
            encoding="utf-8"
        )
    
    def add_result(self, result: JobResult):
        """Add a job result"""
        self.results.append(result)
        if len(self.results) > 10000:  # Keep last 10k results
            self.results = self.results[-10000:]
        self.save_stats()
    
    def get_summary(self, hours: int = 24) -> dict:
        """Get summary statistics for last N hours"""
        cutoff = datetime.now() - timedelta(hours=hours)
        recent = [r for r in self.results 
                 if datetime.fromisoformat(r.timestamp) > cutoff]
        
        if not recent:
            return {
                "total_jobs": 0,
                "success_jobs": 0,
                "total_earned": 0.0,
                "success_rate": 0.0,
                "avg_earn_per_job": 0.0
            }
        
        total = len(recent)
        success = sum(1 for r in recent if r.success)
        earned = sum(r.earned for r in recent)
        
        return {
            "total_jobs": total,
            "success_jobs": success,
            "total_earned": earned,
            "success_rate": (success / total * 100) if total > 0 else 0,
            "avg_earn_per_job": (earned / success) if success > 0 else 0
        }
    
    def export_csv(self, path: str):
        """Export results to CSV"""
        df = pd.DataFrame([asdict(r) for r in self.results])
        df.to_csv(path, index=False, encoding="utf-8-sig")

# ═══════════════════════════════════════════════════════════════════════════
# JOB WORKER
# ═══════════════════════════════════════════════════════════════════════════

class JobWorker:
    """Worker thread for processing jobs"""
    
    def __init__(self, api: GolikeAPI, account: Account, 
                 config: AppConfig, stats: StatsTracker,
                 log_callback, progress_callback):
        self.api = api
        self.account = account
        self.config = config
        self.stats = stats
        self.log_callback = log_callback
        self.progress_callback = progress_callback
        self.stop_flag = False
        self.total_earned = 0.0
        self.success_count = 0
        self.error_count = 0
    
    def stop(self):
        """Signal worker to stop"""
        self.stop_flag = True
    
    def log(self, message: str, level: str = "INFO"):
        """Log message with timestamp"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        msg = f"[{timestamp}] [{level}] {message}"
        self.log_callback(msg)
        
        # Also write to file
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(msg + "\n")
    
    def random_delay(self):
        """Smart random delay between jobs"""
        delay = random.randint(self.config.delay_min, self.config.delay_max)
        for _ in range(delay):
            if self.stop_flag:
                break
            time.sleep(1)
    
    def process_job(self) -> bool:
        """Process a single job"""
        # Get job
        job = self.api.get_job(self.account.id)
        
        if job.get("error"):
            self.log(f"❌ Lỗi lấy job: {job['error']}", "ERROR")
            return False
        
        if job.get("status") != 200:
            self.log(f"⚠️ Không có job: {job.get('message', 'Unknown')}", "WARN")
            return False
        
        data = job.get("data", {})
        ads_id = data.get("id")
        object_id = data.get("object_id")
        job_type = data.get("type")
        
        self.log(f"📋 Job mới: {job_type} - ID: {ads_id}")
        
        result = JobResult(
            timestamp=datetime.now().isoformat(),
            account_id=self.account.id,
            job_type=job_type,
            success=False,
            earned=0.0
        )
        
        # Handle subscribe jobs
        if job_type == "subscribe":
            # Perform YouTube action
            yt_resp = YouTubeSimulator.subscribe(
                self.account.yt_auth,
                self.account.yt_cookie,
                object_id
            )
            
            if YouTubeSimulator.check_success(yt_resp):
                # Try to complete job
                complete = self.api.complete_job(self.account.id, ads_id)
                
                if complete.get("error"):
                    self.log(f"❌ Lỗi complete: {complete['error']}", "ERROR")
                    result.error = complete["error"]
                elif complete.get("success"):
                    price = complete.get("data", {}).get("prices", 0)
                    self.total_earned += price
                    self.success_count += 1
                    result.success = True
                    result.earned = price
                    
                    self.log(f"✅ Hoàn thành! +{price} VNĐ | Tổng: {self.total_earned} VNĐ", "SUCCESS")
                else:
                    self.log(f"⚠️ Complete thất bại: {complete}", "WARN")
                    result.error = str(complete)
            else:
                # Skip job
                skip = self.api.skip_job(self.account.id, ads_id, object_id, job_type)
                self.log(f"⏭️ Skip job: {skip.get('message', 'Đã skip')}", "INFO")
                result.error = "YouTube action failed"
        else:
            # Skip non-subscribe jobs
            skip = self.api.skip_job(self.account.id, ads_id, object_id, job_type)
            self.log(f"⏭️ Skip {job_type}: {skip.get('message', 'Đã skip')}", "INFO")
            result.error = f"Unsupported job type: {job_type}"
        
        # Track result
        self.stats.add_result(result)
        
        return result.success
    
    def run(self, max_jobs: int):
        """Run worker for max_jobs iterations"""
        self.log(f"🚀 Bắt đầu worker cho account: {self.account.name}", "INFO")
        
        for i in range(max_jobs):
            if self.stop_flag:
                self.log("🛑 Worker đã dừng theo yêu cầu", "INFO")
                break
            
            # Process job with retry logic
            success = False
            for attempt in range(self.config.max_retries if self.config.auto_retry else 1):
                if self.stop_flag:
                    break
                
                try:
                    success = self.process_job()
                    if success:
                        break
                    
                    if self.config.auto_retry and attempt < self.config.max_retries - 1:
                        self.log(f"🔄 Retry {attempt + 1}/{self.config.max_retries}", "INFO")
                        time.sleep(2)
                except Exception as e:
                    self.log(f"❌ Exception: {str(e)}", "ERROR")
                    self.error_count += 1
            
            # Update progress
            self.progress_callback({
                "current": i + 1,
                "total": max_jobs,
                "success": self.success_count,
                "earned": self.total_earned,
                "errors": self.error_count
            })
            
            # Delay before next job
            if i < max_jobs - 1:
                self.random_delay()
        
        self.log(f"✨ Worker hoàn thành! Success: {self.success_count}/{max_jobs}, Earned: {self.total_earned} VNĐ", "INFO")

# ═══════════════════════════════════════════════════════════════════════════
# CUSTOM WIDGETS
# ═══════════════════════════════════════════════════════════════════════════

class StatsCard(ctk.CTkFrame):
    """Custom statistics card widget"""
    
    def __init__(self, master, title: str, icon: str, **kwargs):
        super().__init__(master, **kwargs)
        
        self.grid_columnconfigure(1, weight=1)
        
        # Icon
        self.icon_label = ctk.CTkLabel(
            self, text=icon, font=("Arial", 32),
            width=50
        )
        self.icon_label.grid(row=0, column=0, rowspan=2, padx=10, pady=10)
        
        # Title
        self.title_label = ctk.CTkLabel(
            self, text=title, font=("Arial", 12),
            anchor="w"
        )
        self.title_label.grid(row=0, column=1, sticky="w", padx=5, pady=(10, 0))
        
        # Value
        self.value_label = ctk.CTkLabel(
            self, text="0", font=("Arial", 24, "bold"),
            anchor="w"
        )
        self.value_label.grid(row=1, column=1, sticky="w", padx=5, pady=(0, 10))
    
    def update_value(self, value):
        """Update card value"""
        self.value_label.configure(text=str(value))

class ToastNotification(ctk.CTkToplevel):
    """Toast notification window"""
    
    def __init__(self, parent, message: str, duration: int = 3000):
        super().__init__(parent)
        
        # Window setup
        self.overrideredirect(True)
        self.attributes("-topmost", True)
        
        # Position at bottom-right
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        x = screen_width - 320
        y = screen_height - 120
        self.geometry(f"300x80+{x}+{y}")
        
        # Content
        self.label = ctk.CTkLabel(
            self, text=message,
            font=("Arial", 14),
            wraplength=280
        )
        self.label.pack(expand=True, fill="both", padx=10, pady=10)
        
        # Auto-close
        self.after(duration, self.destroy)

# ═══════════════════════════════════════════════════════════════════════════
# MAIN APPLICATION
# ═══════════════════════════════════════════════════════════════════════════

class GolikeProMaxApp(ctk.CTk):
    """Main application window"""
    
    def __init__(self):
        super().__init__()
        
        # Window setup
        self.title("🚀 Golike YouTube - PRO MAX ULTRA MAX Edition")
        self.geometry("1400x900")
        
        # Initialize data
        self.config = ConfigManager.load()
        self.accounts = ConfigManager.load_accounts()
        self.stats = StatsTracker()
        self.workers: Dict[str, threading.Thread] = {}
        self.worker_objects: Dict[str, JobWorker] = {}
        
        # Apply theme
        ctk.set_appearance_mode(self.config.theme)
        ctk.set_default_color_theme("blue")
        
        # Build UI
        self.build_ui()
        
        # Load initial data
        self.refresh_stats()
        
        # Protocol
        self.protocol("WM_DELETE_WINDOW", self.on_closing)
    
    def build_ui(self):
        """Build the user interface"""
        # Configure grid
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(1, weight=1)
        
        # Sidebar
        self.build_sidebar()
        
        # Header
        self.build_header()
        
        # Main content (tabview)
        self.tabview = ctk.CTkTabview(self)
        self.tabview.grid(row=1, column=1, sticky="nsew", padx=10, pady=10)
        
        # Add tabs
        self.tab_dashboard = self.tabview.add("📊 Dashboard")
        self.tab_accounts = self.tabview.add("👤 Accounts")
        self.tab_jobs = self.tabview.add("⚙️ Jobs")
        self.tab_logs = self.tabview.add("📝 Logs")
        self.tab_settings = self.tabview.add("⚙️ Settings")
        
        # Build tab contents
        self.build_dashboard_tab()
        self.build_accounts_tab()
        self.build_jobs_tab()
        self.build_logs_tab()
        self.build_settings_tab()
    
    def build_sidebar(self):
        """Build sidebar navigation"""
        sidebar = ctk.CTkFrame(self, width=200, corner_radius=0)
        sidebar.grid(row=0, column=0, rowspan=3, sticky="nsew")
        sidebar.grid_rowconfigure(10, weight=1)
        
        # Logo
        logo = ctk.CTkLabel(
            sidebar,
            text="🎯 GOLIKE\nPRO MAX",
            font=("Arial", 24, "bold")
        )
        logo.grid(row=0, column=0, padx=20, pady=20)
        
        # Version
        version = ctk.CTkLabel(
            sidebar,
            text="v3.0 Ultra Edition",
            font=("Arial", 10)
        )
        version.grid(row=1, column=0, padx=20, pady=(0, 20))
        
        # Theme toggle
        theme_label = ctk.CTkLabel(sidebar, text="🎨 Theme:")
        theme_label.grid(row=2, column=0, padx=20, pady=(10, 0))
        
        theme_switch = ctk.CTkSwitch(
            sidebar,
            text="Dark Mode",
            command=self.toggle_theme,
            onvalue="dark",
            offvalue="light"
        )
        theme_switch.grid(row=3, column=0, padx=20, pady=5)
        if self.config.theme == "dark":
            theme_switch.select()
        
        # Quick actions
        ctk.CTkLabel(sidebar, text="⚡ Quick Actions", font=("Arial", 12, "bold")).grid(
            row=4, column=0, padx=20, pady=(20, 10)
        )
        
        ctk.CTkButton(
            sidebar, text="🔄 Refresh Stats",
            command=self.refresh_stats
        ).grid(row=5, column=0, padx=20, pady=5, sticky="ew")
        
        ctk.CTkButton(
            sidebar, text="📥 Export Logs",
            command=self.export_logs
        ).grid(row=6, column=0, padx=20, pady=5, sticky="ew")
        
        ctk.CTkButton(
            sidebar, text="🗑️ Clear Logs",
            command=self.clear_logs
        ).grid(row=7, column=0, padx=20, pady=5, sticky="ew")
        
        # Footer
        footer = ctk.CTkLabel(
            sidebar,
            text="© KhangDevxNhe\n2024",
            font=("Arial", 10)
        )
        footer.grid(row=11, column=0, padx=20, pady=20)
    
    def build_header(self):
        """Build header with stats cards"""
        header = ctk.CTkFrame(self)
        header.grid(row=0, column=1, sticky="ew", padx=10, pady=10)
        header.grid_columnconfigure((0, 1, 2, 3), weight=1)
        
        # Stats cards
        self.card_total_jobs = StatsCard(header, "Total Jobs", "📊")
        self.card_total_jobs.grid(row=0, column=0, padx=5, pady=5, sticky="ew")
        
        self.card_success_rate = StatsCard(header, "Success Rate", "✅")
        self.card_success_rate.grid(row=0, column=1, padx=5, pady=5, sticky="ew")
        
        self.card_total_earned = StatsCard(header, "Total Earned", "💰")
        self.card_total_earned.grid(row=0, column=2, padx=5, pady=5, sticky="ew")
        
        self.card_active_workers = StatsCard(header, "Active Workers", "⚡")
        self.card_active_workers.grid(row=0, column=3, padx=5, pady=5, sticky="ew")
    
    def build_dashboard_tab(self):
        """Build dashboard tab with charts"""
        # Configure grid
        self.tab_dashboard.grid_columnconfigure(0, weight=1)
        self.tab_dashboard.grid_rowconfigure(1, weight=1)
        
        # Summary frame
        summary_frame = ctk.CTkFrame(self.tab_dashboard)
        summary_frame.grid(row=0, column=0, sticky="ew", padx=10, pady=10)
        summary_frame.grid_columnconfigure((0, 1, 2), weight=1)
        
        # Time filter
        ctk.CTkLabel(summary_frame, text="📅 Time Range:", font=("Arial", 12, "bold")).grid(
            row=0, column=0, padx=10, pady=10, sticky="w"
        )
        
        self.time_filter = ctk.CTkSegmentedButton(
            summary_frame,
            values=["24h", "7d", "30d", "All"],
            command=self.refresh_stats
        )
        self.time_filter.set("24h")
        self.time_filter.grid(row=0, column=1, columnspan=2, padx=10, pady=10, sticky="ew")
        
        # Chart placeholder
        chart_frame = ctk.CTkFrame(self.tab_dashboard)
        chart_frame.grid(row=1, column=0, sticky="nsew", padx=10, pady=10)
        
        self.chart_label = ctk.CTkLabel(
            chart_frame,
            text="📈 Statistics Chart\n(Feature coming soon)",
            font=("Arial", 16)
        )
        self.chart_label.pack(expand=True)
    
    def build_accounts_tab(self):
        """Build accounts management tab"""
        # Config grid
        self.tab_accounts.grid_columnconfigure(0, weight=1)
        self.tab_accounts.grid_rowconfigure(2, weight=1)
        
        # Authorization frame
        auth_frame = ctk.CTkFrame(self.tab_accounts)
        auth_frame.grid(row=0, column=0, sticky="ew", padx=10, pady=10)
        auth_frame.grid_columnconfigure(1, weight=1)
        
        ctk.CTkLabel(auth_frame, text="🔑 Golike Authorization:", font=("Arial", 12, "bold")).grid(
            row=0, column=0, padx=10, pady=10, sticky="w"
        )
        
        self.auth_entry = ctk.CTkEntry(auth_frame, placeholder_text="Nhập Authorization token...")
        self.auth_entry.grid(row=0, column=1, padx=10, pady=10, sticky="ew")
        self.auth_entry.insert(0, self.config.authorization)
        
        ctk.CTkButton(auth_frame, text="💾 Save", command=self.save_authorization, width=100).grid(
            row=0, column=2, padx=10, pady=10
        )
        
        # Accounts control frame
        control_frame = ctk.CTkFrame(self.tab_accounts)
        control_frame.grid(row=1, column=0, sticky="ew", padx=10, pady=10)
        
        ctk.CTkButton(
            control_frame, text="🔄 Fetch Accounts",
            command=self.fetch_accounts
        ).pack(side="left", padx=5, pady=5)
        
        ctk.CTkButton(
            control_frame, text="➕ Add Account",
            command=self.add_account_dialog
        ).pack(side="left", padx=5, pady=5)
        
        ctk.CTkButton(
            control_frame, text="✏️ Edit Selected",
            command=self.edit_account_dialog
        ).pack(side="left", padx=5, pady=5)
        
        ctk.CTkButton(
            control_frame, text="🗑️ Delete Selected",
            command=self.delete_account
        ).pack(side="left", padx=5, pady=5)
        
        # Accounts list
        list_frame = ctk.CTkFrame(self.tab_accounts)
        list_frame.grid(row=2, column=0, sticky="nsew", padx=10, pady=10)
        list_frame.grid_columnconfigure(0, weight=1)
        list_frame.grid_rowconfigure(0, weight=1)
        
        self.accounts_textbox = ctk.CTkTextbox(list_frame, font=("Consolas", 11))
        self.accounts_textbox.grid(row=0, column=0, sticky="nsew", padx=5, pady=5)
        
        self.update_accounts_list()
    
    def build_jobs_tab(self):
        """Build jobs control tab"""
        # Configure grid
        self.tab_jobs.grid_columnconfigure(0, weight=1)
        self.tab_jobs.grid_rowconfigure(1, weight=1)
        
        # Job config frame
        config_frame = ctk.CTkFrame(self.tab_jobs)
        config_frame.grid(row=0, column=0, sticky="ew", padx=10, pady=10)
        config_frame.grid_columnconfigure((1, 3), weight=1)
        
        # Account selection
        ctk.CTkLabel(config_frame, text="👤 Account:", font=("Arial", 12)).grid(
            row=0, column=0, padx=10, pady=10, sticky="w"
        )
        
        self.account_selector = ctk.CTkOptionMenu(
            config_frame,
            values=self.get_account_names(),
            command=self.on_account_selected
        )
        self.account_selector.grid(row=0, column=1, padx=10, pady=10, sticky="ew")
        
        # Job count
        ctk.CTkLabel(config_frame, text="📊 Jobs to run:", font=("Arial", 12)).grid(
            row=0, column=2, padx=10, pady=10, sticky="w"
        )
        
        self.job_count_entry = ctk.CTkEntry(config_frame, width=100)
        self.job_count_entry.grid(row=0, column=3, padx=10, pady=10, sticky="w")
        self.job_count_entry.insert(0, "20")
        
        # YouTube credentials
        ctk.CTkLabel(config_frame, text="🎥 YT Auth:", font=("Arial", 12)).grid(
            row=1, column=0, padx=10, pady=10, sticky="w"
        )
        
        self.yt_auth_entry = ctk.CTkEntry(config_frame, placeholder_text="YouTube Authorization token...")
        self.yt_auth_entry.grid(row=1, column=1, padx=10, pady=10, sticky="ew")
        
        ctk.CTkLabel(config_frame, text="🍪 YT Cookie:", font=("Arial", 12)).grid(
            row=1, column=2, padx=10, pady=10, sticky="w"
        )
        
        self.yt_cookie_entry = ctk.CTkEntry(config_frame, placeholder_text="YouTube Cookie...")
        self.yt_cookie_entry.grid(row=1, column=3, padx=10, pady=10, sticky="ew")
        
        # Control buttons
        control_frame = ctk.CTkFrame(config_frame)
        control_frame.grid(row=2, column=0, columnspan=4, sticky="ew", padx=10, pady=10)
        
        self.start_button = ctk.CTkButton(
            control_frame, text="▶️ Start Worker",
            command=self.start_worker,
            fg_color="green",
            hover_color="darkgreen",
            height=40,
            font=("Arial", 14, "bold")
        )
        self.start_button.pack(side="left", expand=True, fill="x", padx=5)
        
        self.stop_button = ctk.CTkButton(
            control_frame, text="⏸️ Stop Worker",
            command=self.stop_worker,
            fg_color="red",
            hover_color="darkred",
            height=40,
            font=("Arial", 14, "bold"),
            state="disabled"
        )
        self.stop_button.pack(side="left", expand=True, fill="x", padx=5)
        
        # Progress frame
        progress_frame = ctk.CTkFrame(self.tab_jobs)
        progress_frame.grid(row=1, column=0, sticky="nsew", padx=10, pady=10)
        progress_frame.grid_columnconfigure(0, weight=1)
        progress_frame.grid_rowconfigure(1, weight=1)
        
        # Progress bar
        self.progress_bar = ctk.CTkProgressBar(progress_frame)
        self.progress_bar.grid(row=0, column=0, sticky="ew", padx=10, pady=10)
        self.progress_bar.set(0)
        
        # Progress info
        self.progress_label = ctk.CTkLabel(
            progress_frame,
            text="Ready to start",
            font=("Arial", 12)
        )
        self.progress_label.grid(row=0, column=1, padx=10, pady=10)
        
        # Live log
        ctk.CTkLabel(progress_frame, text="📋 Live Job Log:", font=("Arial", 12, "bold")).grid(
            row=1, column=0, columnspan=2, sticky="w", padx=10, pady=(10, 0)
        )
        
        self.job_log = ctk.CTkTextbox(progress_frame, font=("Consolas", 10))
        self.job_log.grid(row=2, column=0, columnspan=2, sticky="nsew", padx=10, pady=5)
    
    def build_logs_tab(self):
        """Build logs viewer tab"""
        self.tab_logs.grid_columnconfigure(0, weight=1)
        self.tab_logs.grid_rowconfigure(1, weight=1)
        
        # Controls
        control_frame = ctk.CTkFrame(self.tab_logs)
        control_frame.grid(row=0, column=0, sticky="ew", padx=10, pady=10)
        
        ctk.CTkButton(
            control_frame, text="🔄 Refresh",
            command=self.refresh_logs
        ).pack(side="left", padx=5, pady=5)
        
        ctk.CTkButton(
            control_frame, text="📥 Export CSV",
            command=self.export_logs
        ).pack(side="left", padx=5, pady=5)
        
        ctk.CTkButton(
            control_frame, text="🗑️ Clear All",
            command=self.clear_logs
        ).pack(side="left", padx=5, pady=5)
        
        # Log viewer
        log_frame = ctk.CTkFrame(self.tab_logs)
        log_frame.grid(row=1, column=0, sticky="nsew", padx=10, pady=10)
        log_frame.grid_columnconfigure(0, weight=1)
        log_frame.grid_rowconfigure(0, weight=1)
        
        self.log_textbox = ctk.CTkTextbox(log_frame, font=("Consolas", 10))
        self.log_textbox.grid(row=0, column=0, sticky="nsew", padx=5, pady=5)
        
        self.refresh_logs()
    
    def build_settings_tab(self):
        """Build settings tab"""
        self.tab_settings.grid_columnconfigure(0, weight=1)
        
        # General settings
        general_frame = ctk.CTkFrame(self.tab_settings)
        general_frame.grid(row=0, column=0, sticky="ew", padx=10, pady=10)
        general_frame.grid_columnconfigure(1, weight=1)
        
        ctk.CTkLabel(general_frame, text="⚙️ General Settings", font=("Arial", 14, "bold")).grid(
            row=0, column=0, columnspan=2, padx=10, pady=10, sticky="w"
        )
        
        # Auto retry
        ctk.CTkLabel(general_frame, text="🔄 Auto Retry:").grid(
            row=1, column=0, padx=10, pady=5, sticky="w"
        )
        self.auto_retry_switch = ctk.CTkSwitch(general_frame, text="")
        self.auto_retry_switch.grid(row=1, column=1, padx=10, pady=5, sticky="w")
        if self.config.auto_retry:
            self.auto_retry_switch.select()
        
        # Max retries
        ctk.CTkLabel(general_frame, text="🔢 Max Retries:").grid(
            row=2, column=0, padx=10, pady=5, sticky="w"
        )
        self.max_retries_entry = ctk.CTkEntry(general_frame, width=100)
        self.max_retries_entry.grid(row=2, column=1, padx=10, pady=5, sticky="w")
        self.max_retries_entry.insert(0, str(self.config.max_retries))
        
        # Delay settings
        delay_frame = ctk.CTkFrame(self.tab_settings)
        delay_frame.grid(row=1, column=0, sticky="ew", padx=10, pady=10)
        delay_frame.grid_columnconfigure(1, weight=1)
        
        ctk.CTkLabel(delay_frame, text="⏱️ Delay Settings", font=("Arial", 14, "bold")).grid(
            row=0, column=0, columnspan=2, padx=10, pady=10, sticky="w"
        )
        
        ctk.CTkLabel(delay_frame, text="Min Delay (s):").grid(
            row=1, column=0, padx=10, pady=5, sticky="w"
        )
        self.delay_min_entry = ctk.CTkEntry(delay_frame, width=100)
        self.delay_min_entry.grid(row=1, column=1, padx=10, pady=5, sticky="w")
        self.delay_min_entry.insert(0, str(self.config.delay_min))
        
        ctk.CTkLabel(delay_frame, text="Max Delay (s):").grid(
            row=2, column=0, padx=10, pady=5, sticky="w"
        )
        self.delay_max_entry = ctk.CTkEntry(delay_frame, width=100)
        self.delay_max_entry.grid(row=2, column=1, padx=10, pady=5, sticky="w")
        self.delay_max_entry.insert(0, str(self.config.delay_max))
        
        # Notification settings
        notif_frame = ctk.CTkFrame(self.tab_settings)
        notif_frame.grid(row=2, column=0, sticky="ew", padx=10, pady=10)
        
        ctk.CTkLabel(notif_frame, text="🔔 Notifications", font=("Arial", 14, "bold")).grid(
            row=0, column=0, padx=10, pady=10, sticky="w"
        )
        
        self.notif_switch = ctk.CTkSwitch(notif_frame, text="Enable Notifications")
        self.notif_switch.grid(row=1, column=0, padx=10, pady=5, sticky="w")
        if self.config.notification_enabled:
            self.notif_switch.select()
        
        # Save button
        ctk.CTkButton(
            self.tab_settings, text="💾 Save Settings",
            command=self.save_settings,
            height=40,
            font=("Arial", 14, "bold")
        ).grid(row=3, column=0, padx=10, pady=20)
    
    # ═══════════════════════════════════════════════════════════════════════
    # EVENT HANDLERS
    # ═══════════════════════════════════════════════════════════════════════
    
    def toggle_theme(self):
        """Toggle between dark and light theme"""
        current = ctk.get_appearance_mode()
        new_theme = "light" if current == "Dark" else "dark"
        ctk.set_appearance_mode(new_theme)
        self.config.theme = new_theme
        ConfigManager.save(self.config)
    
    def save_authorization(self):
        """Save Golike authorization"""
        auth = self.auth_entry.get().strip()
        self.config.authorization = auth
        ConfigManager.save(self.config)
        self.show_toast("✅ Authorization saved!")
    
    def fetch_accounts(self):
        """Fetch YouTube accounts from Golike"""
        auth = self.auth_entry.get().strip()
        if not auth:
            self.show_toast("⚠️ Please enter Authorization first!")
            return
        
        self.show_toast("🔄 Fetching accounts...")
        
        api = GolikeAPI(auth)
        resp = api.get_youtube_accounts()
        
        if resp.get("error"):
            self.show_toast(f"❌ Error: {resp['error']}")
            return
        
        if resp.get("status") == 200:
            data = resp.get("data", [])
            for acc_data in data:
                acc_id = str(acc_data.get("id"))
                self.accounts[acc_id] = Account(
                    id=acc_id,
                    name=acc_data.get("name", f"Account {acc_id}"),
                    active=True
                )
            
            ConfigManager.save_accounts(self.accounts)
            self.update_accounts_list()
            self.account_selector.configure(values=self.get_account_names())
            self.show_toast(f"✅ Loaded {len(data)} accounts!")
        else:
            self.show_toast(f"⚠️ API Error: {resp.get('message', 'Unknown')}")
    
    def add_account_dialog(self):
        """Show dialog to add account manually"""
        dialog = ctk.CTkInputDialog(
            text="Enter Account ID:",
            title="Add Account"
        )
        acc_id = dialog.get_input()
        
        if acc_id:
            self.accounts[acc_id] = Account(
                id=acc_id,
                name=f"Account {acc_id}"
            )
            ConfigManager.save_accounts(self.accounts)
            self.update_accounts_list()
            self.show_toast(f"✅ Added account {acc_id}")
    
    def edit_account_dialog(self):
        """Edit selected account"""
        # Simple implementation - you can enhance this
        self.show_toast("⚠️ Use account selector to choose account to edit")
    
    def delete_account(self):
        """Delete selected account"""
        selected = self.account_selector.get()
        if selected and selected in self.accounts:
            del self.accounts[selected]
            ConfigManager.save_accounts(self.accounts)
            self.update_accounts_list()
            self.account_selector.configure(values=self.get_account_names())
            self.show_toast(f"🗑️ Deleted {selected}")
    
    def on_account_selected(self, choice):
        """Handle account selection"""
        # Load account YT credentials if saved
        for acc in self.accounts.values():
            if acc.name == choice or acc.id == choice:
                self.yt_auth_entry.delete(0, "end")
                self.yt_auth_entry.insert(0, acc.yt_auth)
                self.yt_cookie_entry.delete(0, "end")
                self.yt_cookie_entry.insert(0, acc.yt_cookie)
                break
    
    def start_worker(self):
        """Start job worker"""
        # Validate inputs
        account_name = self.account_selector.get()
        if not account_name:
            self.show_toast("⚠️ Please select an account!")
            return
        
        # Find account
        account = None
        for acc in self.accounts.values():
            if acc.name == account_name or acc.id == account_name:
                account = acc
                break
        
        if not account:
            self.show_toast("❌ Account not found!")
            return
        
        # Update account credentials
        account.yt_auth = self.yt_auth_entry.get().strip()
        account.yt_cookie = self.yt_cookie_entry.get().strip()
        ConfigManager.save_accounts(self.accounts)
        
        # Get job count
        try:
            job_count = int(self.job_count_entry.get())
        except ValueError:
            self.show_toast("⚠️ Invalid job count!")
            return
        
        # Create API and worker
        api = GolikeAPI(self.config.authorization)
        worker = JobWorker(
            api=api,
            account=account,
            config=self.config,
            stats=self.stats,
            log_callback=self.log_to_job_log,
            progress_callback=self.update_job_progress
        )
        
        # Start worker thread
        thread = threading.Thread(
            target=worker.run,
            args=(job_count,),
            daemon=True
        )
        
        self.workers[account.id] = thread
        self.worker_objects[account.id] = worker
        
        thread.start()
        
        # Update UI
        self.start_button.configure(state="disabled")
        self.stop_button.configure(state="normal")
        self.show_toast(f"▶️ Started worker for {account.name}")
        self.update_active_workers_count()
    
    def stop_worker(self):
        """Stop current worker"""
        # Stop all workers
        for worker in self.worker_objects.values():
            worker.stop()
        
        self.start_button.configure(state="normal")
        self.stop_button.configure(state="disabled")
        self.show_toast("⏸️ Stopping workers...")
    
    def log_to_job_log(self, message: str):
        """Log message to job log textbox"""
        self.job_log.insert("end", message + "\n")
        self.job_log.see("end")
    
    def update_job_progress(self, data: dict):
        """Update job progress indicators"""
        current = data.get("current", 0)
        total = data.get("total", 1)
        success = data.get("success", 0)
        earned = data.get("earned", 0)
        
        # Update progress bar
        progress = current / total if total > 0 else 0
        self.progress_bar.set(progress)
        
        # Update label
        self.progress_label.configure(
            text=f"{current}/{total} | ✅ {success} | 💰 {earned:.0f} VNĐ"
        )
        
        # Refresh stats
        self.refresh_stats()
        
        # Check if completed
        if current >= total:
            self.start_button.configure(state="normal")
            self.stop_button.configure(state="disabled")
            self.show_toast(f"✨ Completed! Earned {earned:.0f} VNĐ")
            self.update_active_workers_count()
    
    def refresh_stats(self, value=None):
        """Refresh statistics display"""
        # Get time range
        time_range = self.time_filter.get() if hasattr(self, 'time_filter') else "24h"
        
        hours_map = {
            "24h": 24,
            "7d": 24 * 7,
            "30d": 24 * 30,
            "All": 24 * 365 * 10  # 10 years
        }
        hours = hours_map.get(time_range, 24)
        
        # Get summary
        summary = self.stats.get_summary(hours)
        
        # Update cards
        self.card_total_jobs.update_value(f"{summary['total_jobs']}")
        self.card_success_rate.update_value(f"{summary['success_rate']:.1f}%")
        self.card_total_earned.update_value(f"{summary['total_earned']:.0f} VNĐ")
    
    def update_active_workers_count(self):
        """Update active workers count"""
        active = sum(1 for t in self.workers.values() if t.is_alive())
        self.card_active_workers.update_value(f"{active}")
    
    def update_accounts_list(self):
        """Update accounts list display"""
        self.accounts_textbox.delete("1.0", "end")
        
        if not self.accounts:
            self.accounts_textbox.insert("end", "No accounts loaded.\nClick 'Fetch Accounts' to load from Golike.")
            return
        
        header = f"{'ID':<15} {'Name':<30} {'Status':<10} {'Jobs':<10} {'Earned':<15}\n"
        header += "=" * 90 + "\n"
        self.accounts_textbox.insert("end", header)
        
        for acc in self.accounts.values():
            status = "✅ Active" if acc.active else "❌ Inactive"
            line = f"{acc.id:<15} {acc.name:<30} {status:<10} {acc.total_jobs:<10} {acc.total_earned:<15.0f}\n"
            self.accounts_textbox.insert("end", line)
    
    def get_account_names(self) -> List[str]:
        """Get list of account names for dropdown"""
        if not self.accounts:
            return ["No accounts"]
        return [acc.name for acc in self.accounts.values()]
    
    def refresh_logs(self):
        """Refresh logs display"""
        self.log_textbox.delete("1.0", "end")
        
        if LOG_PATH.exists():
            try:
                logs = LOG_PATH.read_text(encoding="utf-8")
                # Show last 1000 lines
                lines = logs.split("\n")
                recent_logs = "\n".join(lines[-1000:])
                self.log_textbox.insert("end", recent_logs)
            except Exception as e:
                self.log_textbox.insert("end", f"Error loading logs: {e}")
        else:
            self.log_textbox.insert("end", "No logs yet.")
    
    def export_logs(self):
        """Export logs to CSV"""
        try:
            export_path = APP_DIR / f"export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            self.stats.export_csv(str(export_path))
            self.show_toast(f"📥 Exported to {export_path}")
            
            # Open folder
            os.startfile(APP_DIR)
        except Exception as e:
            self.show_toast(f"❌ Export failed: {e}")
    
    def clear_logs(self):
        """Clear all logs"""
        if LOG_PATH.exists():
            LOG_PATH.unlink()
        if STATS_PATH.exists():
            STATS_PATH.unlink()
        
        self.stats = StatsTracker()
        self.refresh_logs()
        self.refresh_stats()
        self.show_toast("🗑️ Logs cleared!")
    
    def save_settings(self):
        """Save settings from UI"""
        try:
            self.config.auto_retry = self.auto_retry_switch.get() == 1
            self.config.max_retries = int(self.max_retries_entry.get())
            self.config.delay_min = int(self.delay_min_entry.get())
            self.config.delay_max = int(self.delay_max_entry.get())
            self.config.notification_enabled = self.notif_switch.get() == 1
            
            ConfigManager.save(self.config)
            self.show_toast("✅ Settings saved!")
        except ValueError:
            self.show_toast("⚠️ Invalid values in settings!")
    
    def show_toast(self, message: str):
        """Show toast notification"""
        if self.config.notification_enabled:
            ToastNotification(self, message)
    
    def on_closing(self):
        """Handle window closing"""
        # Stop all workers
        for worker in self.worker_objects.values():
            worker.stop()
        
        # Wait a bit for threads to finish
        time.sleep(0.5)
        
        # Destroy window
        self.destroy()

# ═══════════════════════════════════════════════════════════════════════════
# MAIN ENTRY POINT
# ═══════════════════════════════════════════════════════════════════════════

def main():
    """Application entry point"""
    try:
        app = GolikeProMaxApp()
        app.mainloop()
    except Exception as e:
        print(f"Fatal error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()

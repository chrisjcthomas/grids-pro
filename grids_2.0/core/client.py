import os
import json
import time
import logging
import re
import requests
import keyring
import keyring.errors
from instagrapi import Client
from instagrapi.exceptions import (
    LoginRequired, TwoFactorRequired, ChallengeRequired,
)

class RedactingFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        msg: str = record.getMessage()
        # Redact common sensitive tokens
        for pattern in [r'sessionid=[^;]+', r'csrftoken=[^;]+', r'"sessionid":"[^"]+"', r'"csrf_token":"[^"]+"']:
            msg = re.sub(pattern, '[REDACTED]', msg)
        record.msg = msg
        record.args = () # prevent formatting with old args
        return True

LOG_FILE = os.path.join(os.path.dirname(__file__), "..", "debug.log")
logging.basicConfig(
    filename=LOG_FILE, level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
log = logging.getLogger("grids.client")
log.addFilter(RedactingFilter())

WEB_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36"
)

IG_BASE = "https://www.instagram.com"
IG_APP_ID = "936619743392459"


class WebLoginError(Exception):
    pass


class WebTwoFactorRequired(Exception):
    def __init__(self, message="", two_factor_info=None):
        super().__init__(message)
        self.two_factor_info = two_factor_info or {}


class SavedSessionInvalid(LoginRequired):
    pass


class ClientWrapper:
    def __init__(self, sessions_dir="sessions", proxy=None):
        self.cl = Client()
        self.cl.delay_range = [1, 3]
        self._challenge_code_callback = None
        self._pending_username = None
        self._pending_password = None
        self._web_session = None
        self._two_factor_info = None
        self._active_username = None
        self.sessions_dir = sessions_dir

        if proxy:
            self.set_proxy(proxy)
        if not os.path.exists(self.sessions_dir):
            os.makedirs(self.sessions_dir)

    def set_challenge_code_callback(self, callback):
        self._challenge_code_callback = callback

    def set_proxy(self, proxy_url):
        self.cl.set_proxy(proxy_url)
        self._proxy = {"https": proxy_url, "http": proxy_url}
        log.info("Proxy set: %s", proxy_url)

    def get_session_path(self, username):
        return os.path.join(self.sessions_dir, f"{username}.json")

    # ------------------------------------------------------------------ #
    #  Web login flow (like a real browser / like original Grids app)
    # ------------------------------------------------------------------ #
    def _create_web_session(self):
        s = requests.Session()
        s.headers.update({
            "User-Agent": WEB_USER_AGENT,
            "Accept": "*/*",
            "Accept-Language": "en-US,en;q=0.9",
            "X-Requested-With": "XMLHttpRequest",
            "Referer": f"{IG_BASE}/",
            "Origin": IG_BASE,
        })
        if hasattr(self, "_proxy"):
            s.proxies = self._proxy
        return s

    def _get_csrf_token(self, session):
        """Visit login page to get initial cookies and CSRF token."""
        # First visit homepage
        session.get(f"{IG_BASE}/", headers={
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "none",
        })

        # Then visit login page (sets all required cookies)
        resp = session.get(f"{IG_BASE}/accounts/login/", headers={
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "same-origin",
            "Referer": f"{IG_BASE}/",
        })
        log.debug("Login page status: %s", resp.status_code)

        csrf = session.cookies.get("csrftoken", "")
        if not csrf:
            match = re.search(r'"csrf_token":"([^"]+)"', resp.text)
            if match:
                csrf = match.group(1)
                session.cookies.set("csrftoken", csrf, domain=".instagram.com")

        if not csrf:
            resp2 = session.get(f"{IG_BASE}/api/v1/web/data/shared_data/")
            csrf = session.cookies.get("csrftoken", "")
            if not csrf:
                try:
                    data = resp2.json()
                    csrf = data.get("config", {}).get("csrf_token", "")
                except Exception:
                    pass

        log.debug("CSRF token: %s", csrf[:20] if csrf else "NONE")
        return csrf

    def login(self, username, password):
        session_path = self.get_session_path(username)

        # Try loading existing session first
        if os.path.exists(session_path):
            try:
                return self._login_from_saved_session(username, session_path)
            except SavedSessionInvalid as e:
                log.info("Saved session invalid for %s: %s", username, e)
                try:
                    os.remove(session_path)
                except OSError:
                    pass
            except requests.RequestException as e:
                # Network failures should not force a new 2FA flow.
                log.warning("Could not validate saved session for %s: %s", username, e)
            except Exception as e:
                log.warning("Could not use saved session for %s: %s", username, e)

        log.info("Web login as %s ...", username)

        s = self._create_web_session()
        self._web_session = s

        csrf = self._get_csrf_token(s)
        if not csrf:
            raise WebLoginError("Could not obtain CSRF token from Instagram")

        time.sleep(1)

        # Web login request (same as browser)
        login_data = {
            "enc_password": f"#PWD_INSTAGRAM_BROWSER:0:{int(time.time())}:{password}",
            "username": username,
            "queryParams": "{}",
            "optIntoOneTap": "false",
            "stopDeletionNonce": "",
            "trustedDeviceRecords": "{}",
        }

        resp = s.post(
            f"{IG_BASE}/accounts/login/ajax/",
            data=login_data,
            headers={
                "x-csrftoken": csrf,
                "x-ig-app-id": IG_APP_ID,
                "x-instagram-ajax": "1",
                "x-requested-with": "XMLHttpRequest",
                "Content-Type": "application/x-www-form-urlencoded",
                "Referer": f"{IG_BASE}/accounts/login/",
                "Sec-Fetch-Dest": "empty",
                "Sec-Fetch-Mode": "cors",
                "Sec-Fetch-Site": "same-origin",
            },
        )

        log.debug("Web login response %s: %s", resp.status_code, resp.text[:500])

        try:
            result = resp.json()
        except Exception:
            raise WebLoginError(f"Invalid response from Instagram (HTTP {resp.status_code})")

        # Handle 2FA
        if result.get("two_factor_required"):
            self._two_factor_info = result.get("two_factor_info", {})
            self._pending_username = username
            self._pending_password = password
            log.info("2FA required for %s", username)
            raise WebTwoFactorRequired(
                "Two-factor authentication required",
                two_factor_info=self._two_factor_info,
            )

        # Handle checkpoint/challenge
        if result.get("checkpoint_url"):
            raise WebLoginError(
                "Instagram requires a security checkpoint. "
                "Please log in via browser first to verify your account."
            )

        if not result.get("authenticated"):
            if result.get("user") is True:
                raise WebLoginError("Incorrect password. Please check and try again.")
            elif result.get("user") is False:
                raise WebLoginError("User not found. Please check your username.")
            else:
                msg = result.get("message", "")
                if not msg:
                    msg = "Login failed. Please check your credentials."
                raise WebLoginError(msg)

        # Success - save session
        self._save_web_session(username, s)
        self._inject_web_session_to_instagrapi(s, username)
        self._active_username = username
        log.info("Successfully logged in as %s via web", username)
        return True

    def submit_2fa_code(self, username, code):
        s = self._web_session
        if not s:
            raise LoginRequired("No pending web session. Call login() first.")
        
        if self._two_factor_info is None:
            raise WebLoginError("No pending 2FA challenge found.")

        two_factor_id = self._two_factor_info.get("two_factor_identifier", "")
        csrf = s.cookies.get("csrftoken", "")

        log.info("Submitting web 2FA for %s ...", username)

        data = {
            "username": username,
            "verificationCode": code,
            "identifier": two_factor_id,
            "queryParams": "{}",
            "trustThisDevice": "1",
        }

        resp = s.post(
            f"{IG_BASE}/accounts/login/ajax/two_factor/",
            data=data,
            headers={
                "x-csrftoken": csrf,
                "x-ig-app-id": IG_APP_ID,
                "x-instagram-ajax": "1",
                "x-requested-with": "XMLHttpRequest",
                "Content-Type": "application/x-www-form-urlencoded",
                "Referer": f"{IG_BASE}/accounts/login/",
                "Sec-Fetch-Dest": "empty",
                "Sec-Fetch-Mode": "cors",
                "Sec-Fetch-Site": "same-origin",
            },
        )

        log.debug("Web 2FA response %s: %s", resp.status_code, resp.text[:500])

        try:
            result = resp.json()
        except Exception:
            raise WebLoginError(f"Invalid 2FA response (HTTP {resp.status_code})")

        if not result.get("authenticated"):
            msg = result.get("message", "Verification failed")
            raise WebLoginError(f"2FA failed: {msg}")

        self._save_web_session(username, s)
        self._inject_web_session_to_instagrapi(s, username)
        self._pending_password = None
        self._two_factor_info = None
        self._active_username = username
        log.info("Successfully logged in as %s via web 2FA", username)
        return True

    def _write_session_metadata(self, username, cookies, timestamp=None):
        session_path = self.get_session_path(username)
        data = {
            "cookies": cookies,
            "username": username,
            "timestamp": timestamp or time.time(),
        }
        with open(session_path, "w") as f:
            json.dump(data, f)

    def _save_web_session(self, username, session):
        cookies = dict(session.cookies)

        # Move sensitive sessionid to secure keyring
        session_id = cookies.pop("sessionid", "")
        if session_id:
            try:
                keyring.set_password("grids_app", f"{username}_sessionid", session_id)
            except Exception as e:
                log.error("Failed to save sessionid to keyring: %s", e)

        self._write_session_metadata(username, cookies)
        log.info("Session metadata saved for %s (sensitive tokens in keyring)", username)

    def _session_explicitly_invalid(self, response):
        """Return True only when Instagram explicitly indicates login is required."""
        status = response.status_code
        if status in (401, 403):
            return True

        location = response.headers.get("Location", "").lower()
        if "accounts/login" in location:
            return True

        if "accounts/login" in response.url.lower():
            return True

        try:
            payload = response.json()
        except Exception:
            payload = {}

        message = str(payload.get("message", "")).lower()
        if message in ("login_required", "user_has_logged_out"):
            return True
        if payload.get("status") == "fail" and "login" in message:
            return True

        return False

    def _validate_saved_session(self, session, cookies):
        """Avoid false negatives; only reject when auth failure is explicit."""
        csrf = cookies.get("csrftoken", "")
        response = session.get(
            f"{IG_BASE}/api/v1/feed/timeline/",
            headers={
                "x-csrftoken": csrf,
                "x-ig-app-id": IG_APP_ID,
                "x-requested-with": "XMLHttpRequest",
                "Referer": f"{IG_BASE}/",
            },
            timeout=20,
        )

        if self._session_explicitly_invalid(response):
            return False
        if response.status_code == 200:
            return True

        # Ambiguous responses should not force a fresh login + 2FA.
        log.warning(
            "Saved session validation returned HTTP %s without explicit auth failure; keeping session",
            response.status_code,
        )
        return True

    def _login_from_saved_session(self, username, session_path):
        with open(session_path) as f:
            data = json.load(f)

        cookies = data.get("cookies", {})
        if not isinstance(cookies, dict):
            raise SavedSessionInvalid("Malformed saved session")

        # Retrieve sensitive sessionid from keyring; migrate legacy on-disk value once.
        session_id = keyring.get_password("grids_app", f"{username}_sessionid")
        if not session_id:
            legacy_session_id = cookies.pop("sessionid", "")
            if legacy_session_id:
                try:
                    keyring.set_password("grids_app", f"{username}_sessionid", legacy_session_id)
                    self._write_session_metadata(
                        username,
                        cookies,
                        timestamp=data.get("timestamp"),
                    )
                    session_id = legacy_session_id
                    log.info("Migrated legacy sessionid from disk to keyring for %s", username)
                except Exception as e:
                    raise SavedSessionInvalid(f"Could not migrate legacy session: {e}")
            else:
                raise SavedSessionInvalid("No sessionid found in secure storage")

        cookies["sessionid"] = session_id

        s = self._create_web_session()
        for name, value in cookies.items():
            s.cookies.set(name, value, domain=".instagram.com")

        try:
            if not self._validate_saved_session(s, cookies):
                raise SavedSessionInvalid("Session expired")
        except requests.RequestException as e:
            # Keep using saved cookies on transient network issues.
            log.warning("Saved session validation request failed: %s", e)

        self._web_session = s
        self._inject_web_session_to_instagrapi(s, username)
        self._active_username = username
        log.info("Resumed web session for %s (tokens retrieved from keyring)", username)
        return True

    def _inject_web_session_to_instagrapi(self, web_session, username):
        """Transfer web session cookies to instagrapi Client for data fetching."""
        cookies = dict(web_session.cookies)
        session_id = cookies.get("sessionid", "")
        csrf_token = cookies.get("csrftoken", "")
        ds_user_id = cookies.get("ds_user_id", "")

        if session_id and ds_user_id:
            self.cl.set_settings({
                "authorization_data": {
                    "ds_user_id": ds_user_id,
                    "sessionid": session_id,
                },
                "cookies": {
                    "csrftoken": csrf_token,
                    "sessionid": session_id,
                    "ds_user_id": ds_user_id,
                    "mid": cookies.get("mid", ""),
                    "ig_did": cookies.get("ig_did", ""),
                    "rur": cookies.get("rur", ""),
                },
                "uuids": {},
            })
            log.info("Injected web session into instagrapi for %s (uid=%s)", username, ds_user_id)

    def login_from_session(self, username):
        session_path = self.get_session_path(username)
        if not os.path.exists(session_path):
            raise FileNotFoundError(f"No session file for {username}")
        return self._login_from_saved_session(username, session_path)

    def logout(self, username):
        target_username = (username or self._active_username or "").strip()

        if target_username:
            session_path = self.get_session_path(target_username)
            if os.path.exists(session_path):
                os.remove(session_path)

            # Remove from secure keyring
            try:
                keyring.delete_password("grids_app", f"{target_username}_sessionid")
            except keyring.errors.PasswordDeleteError:
                pass
            except Exception as e:
                log.error("Failed to delete sessionid from keyring: %s", e)
        else:
            # Best-effort cleanup when username context is missing.
            for file_name in os.listdir(self.sessions_dir):
                if file_name.endswith(".json"):
                    try:
                        os.remove(os.path.join(self.sessions_dir, file_name))
                    except OSError:
                        pass

        self.cl = Client()
        self._web_session = None
        self._two_factor_info = None
        self._active_username = None

    # ------------------------------------------------------------------ #
    #  Web API data fetching
    # ------------------------------------------------------------------ #
    def _web_api_get(self, endpoint):
        s = self._web_session
        if not s:
            raise LoginRequired("No active web session")
        csrf = s.cookies.get("csrftoken", "")
        resp = s.get(
            f"{IG_BASE}/api/v1/{endpoint}",
            headers={
                "x-csrftoken": csrf,
                "x-ig-app-id": IG_APP_ID,
                "x-requested-with": "XMLHttpRequest",
                "Referer": f"{IG_BASE}/",
            },
        )
        log.debug("Web API GET %s -> %s", endpoint, resp.status_code)
        return resp.json()

    def get_feed_web(self):
        """Fetch timeline feed via web API. Returns list of media dicts."""
        items = []
        try:
            data = self._web_api_get("feed/timeline/")
            for item in data.get("feed_items", data.get("items", [])):
                media = item.get("media_or_ad") or item
                if not media.get("image_versions2"):
                    continue
                candidates = media["image_versions2"].get("candidates", [])
                if not candidates:
                    continue
                user = media.get("user", {})
                items.append({
                    "image_url": candidates[0].get("url", ""),
                    "thumbnail_url": candidates[-1].get("url", "") if len(candidates) > 1 else candidates[0].get("url", ""),
                    "username": user.get("username", ""),
                    "profile_pic_url": user.get("profile_pic_url", ""),
                    "pk": media.get("pk", ""),
                    "like_count": media.get("like_count", 0),
                    "media_type": media.get("media_type", 1),
                })
        except Exception as e:
            log.error("get_feed_web failed: %s", e, exc_info=True)
            # Fallback: try GraphQL web endpoint
            try:
                items = self._get_feed_graphql()
            except Exception as e2:
                log.error("GraphQL feed fallback failed: %s", e2, exc_info=True)
        log.info("Fetched %d feed items via web", len(items))
        return items

    def _get_feed_graphql(self):
        """Fallback: fetch own user media via GraphQL."""
        s = self._web_session
        if not s:
            return []
        ds_user_id = s.cookies.get("ds_user_id", "")
        if not ds_user_id:
            return []
        csrf = s.cookies.get("csrftoken", "")
        resp = s.get(
            f"{IG_BASE}/graphql/query/",
            params={
                "query_hash": "e769aa130647d2571c27c44596cb68bd",
                "variables": json.dumps({"id": ds_user_id, "first": 30}),
            },
            headers={
                "x-csrftoken": csrf,
                "x-ig-app-id": IG_APP_ID,
                "x-requested-with": "XMLHttpRequest",
                "Referer": f"{IG_BASE}/",
            },
        )
        data = resp.json()
        edges = (data.get("data", {})
                     .get("user", {})
                     .get("edge_owner_to_timeline_media", {})
                     .get("edges", []))
        items = []
        for edge in edges:
            node = edge.get("node", {})
            items.append({
                "image_url": node.get("display_url", ""),
                "thumbnail_url": node.get("thumbnail_src", node.get("display_url", "")),
                "username": node.get("owner", {}).get("username", ""),
                "profile_pic_url": "",
                "pk": node.get("id", ""),
                "like_count": node.get("edge_liked_by", {}).get("count", 0),
                "media_type": 2 if node.get("is_video") else 1,
            })
        return items

    def get_stories_tray_web(self):
        """Fetch stories tray via web API. Returns list of story user dicts."""
        stories = []
        try:
            data = self._web_api_get("feed/reels_tray/")
            for tray_item in data.get("tray", []):
                user = tray_item.get("user", {})
                stories.append({
                    "user_id": user.get("pk", ""),
                    "username": user.get("username", ""),
                    "profile_pic_url": user.get("profile_pic_url", ""),
                    "has_unseen": tray_item.get("seen", 0) < tray_item.get("latest_reel_media", 1),
                })
        except Exception as e:
            log.error("get_stories_tray_web failed: %s", e, exc_info=True)
        log.info("Fetched %d story trays via web", len(stories))
        return stories

    def get_user_stories_web(self, user_id):
        """Fetch stories for a single user. Returns list of story item dicts."""
        items = []
        try:
            data = self._web_api_get(f"feed/user/{user_id}/story/")
            reel = data.get("reel") or {}
            for item in reel.get("items", []):
                candidates = (item.get("image_versions2") or {}).get("candidates", [])
                video_versions = item.get("video_versions", [])
                media_url = ""
                is_video = False
                if video_versions:
                    media_url = video_versions[0].get("url", "")
                    is_video = True
                elif candidates:
                    media_url = candidates[0].get("url", "")

                items.append({
                    "pk": item.get("pk", ""),
                    "media_url": media_url,
                    "is_video": is_video,
                    "taken_at": item.get("taken_at", 0),
                    "user": reel.get("user", {}),
                })
        except Exception as e:
            log.error("get_user_stories_web(%s) failed: %s", user_id, e, exc_info=True)
        log.info("Fetched %d story items for user %s", len(items), user_id)
        return items

    def get_user_info(self, username):
        return self.cl.user_info_by_username(username)



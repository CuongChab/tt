import random
import requests
import re
import threading
import time
from hashlib import md5
from time import time as T
import secrets
import queue
import os
import gc


class Signature:
    def __init__(self, params: str, data: str, cookies: str) -> None:

        self.params = params
        self.data = data
        self.cookies = cookies

    def hash(self, data: str) -> str:
        return str(md5(data.encode()).hexdigest())

    def calc_gorgon(self) -> str:
        gorgon = self.hash(self.params)
        if self.data:
            gorgon += self.hash(self.data)
        else:
            gorgon += str("0"*32)
        if self.cookies:
            gorgon += self.hash(self.cookies)
        else:
            gorgon += str("0"*32)
        gorgon += str("0"*32)
        return gorgon

    def get_value(self):
        gorgon = self.calc_gorgon()

        return self.encrypt(gorgon)

    def encrypt(self, data: str):
        unix = int(T())
        len = 0x14
        key = [
            0xDF,
            0x77,
            0xB9,
            0x40,
            0xB9,
            0x9B,
            0x84,
            0x83,
            0xD1,
            0xB9,
            0xCB,
            0xD1,
            0xF7,
            0xC2,
            0xB9,
            0x85,
            0xC3,
            0xD0,
            0xFB,
            0xC3,
        ]

        param_list = []

        for i in range(0, 12, 4):
            temp = data[8 * i : 8 * (i + 1)]
            for j in range(4):
                H = int(temp[j * 2 : (j + 1) * 2], 16)
                param_list.append(H)

        param_list.extend([0x0, 0x6, 0xB, 0x1C])

        H = int(hex(unix), 16)

        param_list.append((H & 0xFF000000) >> 24)
        param_list.append((H & 0x00FF0000) >> 16)
        param_list.append((H & 0x0000FF00) >> 8)
        param_list.append((H & 0x000000FF) >> 0)

        eor_result_list = []

        for A, B in zip(param_list, key):
            eor_result_list.append(A ^ B)

        for i in range(len):

            C = self.reverse(eor_result_list[i])
            D = eor_result_list[(i + 1) % len]
            E = C ^ D

            F = self.rbit(E)
            H = ((F ^ 0xFFFFFFFF) ^ len) & 0xFF
            eor_result_list[i] = H

        result = ""
        for param in eor_result_list:
            result += self.hex_string(param)

        return {"X-Gorgon": ("840280416000" + result), "X-Khronos": str(unix)}

    def rbit(self, num):
        result = ""
        tmp_string = bin(num)[2:]

        while len(tmp_string) < 8:
            tmp_string = "0" + tmp_string

        for i in range(0, 8):
            result = result + tmp_string[7 - i]

        return int(result, 2)

    def hex_string(self, num):
        tmp_string = hex(num)[2:]

        if len(tmp_string) < 2:
            tmp_string = "0" + tmp_string

        return tmp_string

    def reverse(self, num):
        tmp_string = self.hex_string(num)

        return int(tmp_string[1:] + tmp_string[:1], 16)

link = input('Link Video TIKTOK: ')

# Pool các User-Agent để rotation
USER_AGENTS = [
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/127.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/127.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Safari/605.1.15',
    'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/127.0.0.0 Safari/537.36'
]

# Headers tối ưu cho việc lấy video ID
def get_optimized_headers_id():
    return {
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8',
        'Accept-Encoding': 'gzip, deflate, br',
        'Accept-Language': 'en-US,en;q=0.9,vi;q=0.8',
        'Cache-Control': 'no-cache',
        'Connection': 'keep-alive',
        'DNT': '1',
        'Pragma': 'no-cache',
        'Sec-CH-UA': '"Not)A;Brand";v="99", "Google Chrome";v="127", "Chromium";v="127"',
        'Sec-CH-UA-Mobile': '?0',
        'Sec-CH-UA-Platform': '"Windows"',
        'Sec-Fetch-Dest': 'document',
        'Sec-Fetch-Mode': 'navigate',
        'Sec-Fetch-Site': 'none',
        'Sec-Fetch-User': '?1',
        'Upgrade-Insecure-Requests': '1',
        'User-Agent': random.choice(USER_AGENTS)
    }

# Lấy ID video với retry mechanism cải tiến
def get_video_id_with_retry(link, max_retries=5):
    # Chuẩn hóa link trước
    if 'vm.tiktok.com' in link or 'vt.tiktok.com' in link:
        # Resolve shortened URL first
        try:
            response = requests.head(link, allow_redirects=True, timeout=10)
            link = response.url
            print(f"[+] Resolved URL: {link}")
        except:
            pass
    
    for attempt in range(max_retries):
        try:
            print(f"[+] Attempt {attempt + 1}/{max_retries} to get video ID...")
            
            headers = get_optimized_headers_id()
            
            # Thêm session để handle cookies tốt hơn
            session = requests.Session()
            session.headers.update(headers)
            
            response = session.get(link, timeout=12, allow_redirects=True)
            page_content = response.text
            
            print(f"[+] Response status: {response.status_code}, URL: {response.url}")
            
            # Thử nhiều pattern khác nhau theo thứ tự ưu tiên
            patterns = [
                r'"aweme_id":"(\d+)"',
                r'"video":\{"id":"(\d+)"',
                r'"videoId":"(\d+)"',
                r'"itemId":"(\d+)"',
                r'"item_id":"(\d+)"',
                r'video/(\d+)',
                r'aweme_id=(\d+)',
                r'"awemeId":"(\d+)"',
                r'videoID:"(\d+)"',
                r'itemID:"(\d+)"',
                r'"id":"(\d{19})"',  # 19 digit IDs
                r'aweme/detail/(\d+)',
                r'"aweme":.*?"id":"(\d+)"',
                r'window\.__INITIAL_STATE__.*?"aweme_id":"(\d+)"'
            ]
            
            video_id = None
            for i, pattern in enumerate(patterns):
                matches = re.findall(pattern, page_content)
                if matches:
                    # Lấy ID đầu tiên hoặc ID dài nhất
                    video_id = max(matches, key=len) if len(matches) > 1 else matches[0]
                    print(f"[+] Found video ID using pattern {i+1}: {video_id}")
                    break
            
            if video_id:
                session.close()
                return video_id
                    
            # Thử tìm từ URL redirect
            if response.url != link:
                url_patterns = [
                    r'/video/(\d+)',
                    r'/@[^/]+/video/(\d+)',
                    r'/v/(\d+)',
                    r'aweme_id=(\d+)'
                ]
                
                for pattern in url_patterns:
                    url_match = re.search(pattern, response.url)
                    if url_match:
                        video_id = url_match.group(1)
                        print(f"[+] Found video ID from URL: {video_id}")
                        session.close()
                        return video_id
            
            # Thử extract từ meta tags
            meta_patterns = [
                r'<meta[^>]*property="og:url"[^>]*content="[^"]*video/(\d+)',
                r'<meta[^>]*name="twitter:player"[^>]*content="[^"]*video/(\d+)',
                r'<link[^>]*rel="canonical"[^>]*href="[^"]*video/(\d+)'
            ]
            
            for pattern in meta_patterns:
                meta_match = re.search(pattern, page_content, re.IGNORECASE)
                if meta_match:
                    video_id = meta_match.group(1)
                    print(f"[+] Found video ID from meta tags: {video_id}")
                    session.close()
                    return video_id
            
            session.close()
            print(f"[!] No video ID found in attempt {attempt + 1}")
            
            # Debug info cho attempt cuối
            if attempt == max_retries - 1:
                print(f"[DEBUG] Final URL: {response.url}")
                print(f"[DEBUG] Response length: {len(page_content)}")
                print(f"[DEBUG] First 500 chars: {page_content[:500]}")
                
                # Lưu content để debug
                with open('debug_tiktok_page.html', 'w', encoding='utf-8') as f:
                    f.write(page_content)
                print("[DEBUG] Page content saved to debug_tiktok_page.html")
                    
        except Exception as e:
            print(f'[!] Attempt {attempt + 1} failed: {e}')
            if attempt < max_retries - 1:
                time.sleep(2)  # Wait longer between retries
            continue
    
    return None

# Hàm backup để thử extract từ URL trực tiếp
def extract_id_from_url(url):
    # Thử extract trực tiếp từ URL patterns
    url_patterns = [
        r'tiktok\.com/@[^/]+/video/(\d+)',
        r'tiktok\.com/v/(\d+)',
        r'tiktok\.com/video/(\d+)',
        r'vm\.tiktok\.com/([A-Za-z0-9]+)',
        r'vt\.tiktok\.com/([A-Za-z0-9]+)'
    ]
    
    for pattern in url_patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    
    return None

# Lấy video ID với fallback methods
print('[+] Đang lấy Video ID...')
video_id = get_video_id_with_retry(link)

if not video_id:
    print('[!] Thử method backup...')
    video_id = extract_id_from_url(link)
    if video_id:
        print(f'[+] Lấy ID từ URL pattern: {video_id}')

if not video_id:
    print('[!] Thử lấy ID từ shortened URL...')
    try:
        # Final attempt with different approach
        response = requests.get(link, allow_redirects=True, timeout=15)
        full_url = response.url
        print(f'[+] Full URL: {full_url}')
        
        # Try simple regex on full URL
        simple_match = re.search(r'video/(\d+)', full_url)
        if simple_match:
            video_id = simple_match.group(1)
            print(f'[+] Extracted from final URL: {video_id}')
    except:
        pass

if video_id and len(video_id) >= 10:  # Validate ID length
    print(f'[+] ✅ Lấy ID Video thành công: {video_id}')
else:
    print('[-] ❌ Không thể lấy ID Video sau tất cả các phương pháp')
    print('[!] Vui lòng kiểm tra:')
    print('    1. Link TikTok có đúng định dạng không')
    print('    2. Video có public không') 
    print('    3. Thử copy link khác từ TikTok app')
    print('    4. Kiểm tra file debug_tiktok_page.html nếu có')
    input('[!] Nhấn Enter để thoát...')
    exit(1)


# Tối ưu proxy selection
proxy_list = []
try:
    with open('proxy.txt', 'r', encoding='utf8') as f:
        for line in f:
            line = line.strip().replace('us 30ng |', '')
            parts = line.split(":")
            if len(parts) >= 4:
                proxy_list.append({
                    "http": f"http://{parts[2].strip()}:{parts[3].strip()}@{parts[0].strip()}:{parts[1].strip()}",
                    "https": f"http://{parts[2].strip()}:{parts[3].strip()}@{parts[0].strip()}:{parts[1].strip()}",
                })
    print(f"[+] Loaded {len(proxy_list)} proxies")
except FileNotFoundError:
    print("[!] proxy.txt not found, running without proxies")

def get_random_proxy():
    return random.choice(proxy_list) if proxy_list else None

# Session pool tối ưu với connection pooling
class OptimizedSession:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'Connection': 'keep-alive',
            'Accept-Encoding': 'gzip, deflate',
        })
        # Tối ưu connection pool
        adapter = requests.adapters.HTTPAdapter(
            pool_connections=5,
            pool_maxsize=10,
            max_retries=0
        )
        self.session.mount('http://', adapter)
        self.session.mount('https://', adapter)
    
    def close(self):
        self.session.close()

session_pool = queue.Queue(maxsize=30)  # Giảm pool size để tiết kiệm memory

def get_session():
    try:
        return session_pool.get_nowait()
    except queue.Empty:
        return OptimizedSession()

def return_session(session):
    try:
        session_pool.put_nowait(session)
    except queue.Full:
        session.close()
def handle_response(resp: dict):
    # Lấy key đầu tiên
    first_key = next(iter(resp), None)
    # Chỉ xử lý khi key đầu là 'status_code' và giá trị của nó == 0
    if first_key == 'status_code' and resp.get('status_code') == 0:
        extra = resp.get('extra', {})
        log_pb = resp.get('log_pb', {})
        if 'now' in extra and 'impr_id' in log_pb:
            return True
    return False

# Cache tối ưu với cleanup tự động
signature_cache = {}
signature_cache_time = {}
CACHE_CLEANUP_INTERVAL = 100  # Cleanup mỗi 100 requests
request_count = 0

def get_cached_signature(params, data, cookies):
    global request_count
    request_count += 1
    
    # Cleanup cache định kỳ
    if request_count % CACHE_CLEANUP_INTERVAL == 0:
        current_time = time.time()
        expired_keys = [k for k, t in signature_cache_time.items() if current_time - t > 30]
        for k in expired_keys:
            signature_cache.pop(k, None)
            signature_cache_time.pop(k, None)
        gc.collect()  # Force garbage collection
    
    cache_key = f"{params}_{data}_{cookies}"
    current_time = time.time()
    
    if cache_key in signature_cache and current_time - signature_cache_time[cache_key] < 30:
        return signature_cache[cache_key]
    
    sig = Signature(params=params, data=data, cookies=cookies).get_value()
    signature_cache[cache_key] = sig
    signature_cache_time[cache_key] = current_time
    return sig

# Thống kê tối ưu
stats = {'success': 0, 'failed': 0, 'total': 0, 'start_time': time.time()}
stats_lock = threading.Lock()

def update_stats(success=True):
    with stats_lock:
        stats['total'] += 1
        if success:
            stats['success'] += 1
        else:
            stats['failed'] += 1
        
        # Hiển thị stats mỗi 50 requests thay vì 100
        if stats['total'] % 50 == 0:
            elapsed = time.time() - stats['start_time']
            rps = stats['total'] / elapsed if elapsed > 0 else 0
            success_rate = stats['success']/stats['total']*100 if stats['total'] > 0 else 0
            print(f"[STATS] Total: {stats['total']}, Success: {stats['success']}, Failed: {stats['failed']}, Rate: {success_rate:.1f}%, RPS: {rps:.1f}")

# Pre-generate values để tối ưu performance
class PreGenerated:
    def __init__(self):
        self.hex_values = [secrets.token_hex(16) for _ in range(20)]
        self.device_ids = [random.randint(6900000000000000000, 6999999999999999999) for _ in range(20)]
        self.iids = [random.randint(6950000000000000000, 6999999999999999999) for _ in range(20)]
        self.timestamps = [random.randint(1577836800, 1735689599) for _ in range(20)]
        self.index = 0
    
    def get_hex(self):
        val = self.hex_values[self.index % len(self.hex_values)]
        self.index += 1
        return val
    
    def get_device_id(self):
        return self.device_ids[self.index % len(self.device_ids)]
    
    def get_iid(self):
        return self.iids[self.index % len(self.iids)]
    
    def get_timestamp(self):
        return self.timestamps[self.index % len(self.timestamps)]
    
    def refresh_if_needed(self):
        if self.index >= len(self.hex_values) * 0.8:  # Refresh when 80% used
            self.hex_values = [secrets.token_hex(16) for _ in range(20)]
            self.device_ids = [random.randint(6900000000000000000, 6999999999999999999) for _ in range(20)]
            self.iids = [random.randint(6950000000000000000, 6999999999999999999) for _ in range(20)]
            self.timestamps = [random.randint(1577836800, 1735689599) for _ in range(20)]
            self.index = 0

# Global pre-generated instance
pregen = PreGenerated()

def send_view():
    url_view = 'https://api16-core-c-alisg.tiktokv.com/aweme/v1/aweme/stats/?ac=WIFI&op_region=VN'
    
    # Thread-local pre-generated values
    local_pregen = PreGenerated()
    request_counter = 0
    
    while True:
        try:
            request_counter += 1
            
            # Refresh pre-generated values if needed
            if request_counter % 16 == 0:
                local_pregen.refresh_if_needed()
            
            # Get optimized session
            session_obj = get_session()
            session = session_obj.session
            
            # Use pre-generated values
            random_hex = local_pregen.get_hex()
            device_id = local_pregen.get_device_id()
            iid = local_pregen.get_iid()
            random_timestamp = local_pregen.get_timestamp()
            
            # Cached signature
            sig = get_cached_signature('ac=WIFI&op_region=VN', '', '')
            
            # Optimized headers với ít fields hơn
            headers_view = {
                'Host': 'api16-core-c-alisg.tiktokv.com',
                'Content-Type': 'application/x-www-form-urlencoded',
                'User-Agent': 'TikTok 37.0.4 rv:174014 (iPhone; iOS 14.2; ar_SA@calendar=gregorian) Cronet',
                'X-Tt-Token': f'01{random_hex}0263ef2c096122cc1a97dec9cd12a6c75d81d3994668adfbb3ffca278855dd15c8056ad18161b26379bbf95d25d1f065abd5dd3a812f149ca11cf57e4b85ebac39d - 1.0.0',
                'X-Ss-Stub': '727D102356930EE8C1F61B112F038D96',
                'X-Khronos': sig['X-Khronos'],
                'X-Gorgon': sig['X-Gorgon'],
                'X-Common-Params-V2': (
                    f"app_name=musical_ly&version_code=17.4.0&device_id={device_id}"
                    f"&iid={iid}&aid=1233&carrier_region=VN&sys_region=VN"
                    "&account_region=VN&residence=VN&current_region=VN"
                    "&device_platform=iphone&os_version=14.2&language=ar"
                    "&app_language=ar&locale=ar&tz_name=Asia%2FHo_Chi_Minh"
                ),
            }
            
            # Optimized data
            data = {
                'action_time': int(time.time()),
                'aweme_type': 0,
                'first_install_time': random_timestamp,
                'item_id': video_id,
                'play_delta': 1,
                'tab_type': 4
            }
            
            # Get proxy if available
            proxy = get_random_proxy()
            
            # Send request với timeout ngắn hơn
            r = session.post(
                url_view, 
                data=data, 
                headers=headers_view, 
                cookies={'sessionid': random_hex},
                timeout=3,  # Giảm timeout xuống 3s
                proxies=proxy
            )
            
            # Quick response processing
            try:
                resp = r.json()
                success = resp.get('status_code') == 0
                update_stats(success)
                
                if success and request_counter % 10 == 0:  # Chỉ print mỗi 10 requests thành công
                    print(f"[✓] Views sent successfully")
                elif not success and request_counter % 5 == 0:  # Print lỗi mỗi 5 requests
                    print(f"[✗] Failed - Code: {resp.get('status_code', 'Unknown')}")
                    
            except ValueError:
                update_stats(False)
                
            # Return session to pool
            return_session(session_obj)
            
            # Shorter sleep để tăng tốc độ
            time.sleep(random.uniform(0.05, 0.15))
            
        except (requests.exceptions.Timeout, requests.exceptions.ConnectionError):
            update_stats(False)
            time.sleep(0.1)
            continue
        except Exception as e:
            update_stats(False)
            if request_counter % 20 == 0:  # Chỉ print lỗi mỗi 20 requests
                print(f"[!] Error: {e}")
            continue


# Khởi tạo session pool tối ưu
print("[+] Khởi tạo session pool...")
for _ in range(30):  # Giảm số session để tiết kiệm memory
    session_obj = OptimizedSession()
    try:
        session_pool.put_nowait(session_obj)
    except queue.Full:
        session_obj.close()
        break

print(f"[+] Đã khởi tạo {session_pool.qsize()} sessions")

# Tối ưu số lượng thread
num_threads = min(200, os.cpu_count() * 25)  # Giảm số thread để ổn định hơn
print(f"[+] Sử dụng {num_threads} threads (CPU cores: {os.cpu_count()})")

# Khởi tạo threads với error handling
threads = []
for i in range(num_threads):
    try:
        t = threading.Thread(target=send_view, name=f"ViewBot-{i}", daemon=True)
        t.start()
        threads.append(t)
        
        # Delay nhỏ để tránh burst
        if i % 10 == 0 and i > 0:
            time.sleep(0.05)
        
    except Exception as e:
        print(f"[!] Failed to start thread {i}: {e}")
        break

print(f"[+] Đã khởi động {len(threads)} threads")
print("[+] Bot đang chạy... Nhấn Ctrl+C để dừng")

try:
    # Monitor threads
    while True:
        alive_threads = sum(1 for t in threads if t.is_alive())
        if alive_threads == 0:
            print("[!] All threads stopped unexpectedly")
            break
        time.sleep(10)
        
except KeyboardInterrupt:
    print("\n[!] Đang dừng bot...")
    
    # Final statistics
    elapsed = time.time() - stats['start_time']
    total_rps = stats['total'] / elapsed if elapsed > 0 else 0
    
    print(f"[FINAL STATS] Total: {stats['total']}, Success: {stats['success']}, Failed: {stats['failed']}")
    if stats['total'] > 0:
        print(f"[FINAL STATS] Success Rate: {stats['success']/stats['total']*100:.1f}%")
    print(f"[FINAL STATS] Average RPS: {total_rps:.1f}")
    print(f"[FINAL STATS] Runtime: {elapsed:.1f}s")
    
    # Cleanup sessions
    cleaned = 0
    while not session_pool.empty():
        try:
            session_obj = session_pool.get_nowait()
            session_obj.close()
            cleaned += 1
        except queue.Empty:
            break
    print(f"[+] Cleaned up {cleaned} sessions")

except Exception as e:
    print(f"[!] Unexpected error: {e}")

import random
import string
import time
from datetime import datetime, timedelta
from collections import defaultdict

import utils.transport
import utils.session
class URLShortener:
    def __init__(self):
        self.url_map = {}  # short -> {long, created, expiry, clicks, last_clicks}
        self.reverse_map = {}  # long -> short
        self.rate_limit = {}  # ip -> [timestamps]
        self.rate_limit_max = 10  # max requests per minute
        
    def generate_short_code(self, length=6):
        """Generate random short code"""
        chars = string.ascii_letters + string.digits
        while True:
            code = ''.join(random.choice(chars) for _ in range(length))
            if code not in self.url_map:
                return code
    
    def shorten(self, long_url, custom_code=None, expiry_hours=None, ip="127.0.0.1"):
        """Shorten a URL"""
        # Rate limiting check
        if not self.check_rate_limit(ip):
            return None, "Rate limit exceeded. Try again later."
        
        # Check if URL already shortened
        if long_url in self.reverse_map:
            short_code = self.reverse_map[long_url]
            if short_code in self.url_map:
                return short_code, "URL already shortened"
        
        # Generate or use custom code
        if custom_code:
            if custom_code in self.url_map:
                return None, "Custom code already exists"
            short_code = custom_code
        else:
            short_code = self.generate_short_code()
        
        # Calculate expiry
        expiry = None
        if expiry_hours:
            expiry = datetime.now() + timedelta(hours=expiry_hours)
        
        # Store mapping
        self.url_map[short_code] = {
            'long': long_url,
            'created': datetime.now(),
            'expiry': expiry,
            'clicks': 0,
            'last_clicks': []
        }
        self.reverse_map[long_url] = short_code
        
        return short_code, "Success"
    
    def expand(self, short_code, ip="127.0.0.1"):
        """Expand short URL to long URL"""
        if short_code not in self.url_map:
            return None, "Short URL not found"
        
        data = self.url_map[short_code]
        
        # Check expiry
        if data['expiry'] and datetime.now() > data['expiry']:
            del self.url_map[short_code]
            del self.reverse_map[data['long']]
            return None, "URL expired"
        
        # Track click
        data['clicks'] += 1
        data['last_clicks'].append({
            'time': datetime.now(),
            'ip': ip
        })
        
        # Keep only last 100 clicks
        if len(data['last_clicks']) > 100:
            data['last_clicks'] = data['last_clicks'][-100:]
        
        return data['long'], "Success"
    
    def check_rate_limit(self, ip):
        """Check if IP is within rate limit"""
        now = time.time()
        
        if ip not in self.rate_limit:
            self.rate_limit[ip] = []
        
        # Remove timestamps older than 1 minute
        self.rate_limit[ip] = [t for t in self.rate_limit[ip] if now - t < 60]
        
        if len(self.rate_limit[ip]) >= self.rate_limit_max:
            return False
        
        self.rate_limit[ip].append(now)
        return True
    
    def get_analytics(self, short_code):
        """Get analytics for a short URL"""
        if short_code not in self.url_map:
            return None
        
        data = self.url_map[short_code]
        
        analytics = {
            'short_code': short_code,
            'long_url': data['long'],
            'created': data['created'].strftime('%Y-%m-%d %H:%M:%S'),
            'expiry': data['expiry'].strftime('%Y-%m-%d %H:%M:%S') if data['expiry'] else 'Never',
            'total_clicks': data['clicks'],
            'recent_clicks': len(data['last_clicks']),
            'unique_ips': len(set(c['ip'] for c in data['last_clicks']))
        }
        
        return analytics
    
    def list_all(self):
        """List all URLs"""
        return list(self.url_map.keys())
    
    def delete(self, short_code):
        """Delete a short URL"""
        if short_code not in self.url_map:
            return False
        
        long_url = self.url_map[short_code]['long']
        del self.url_map[short_code]
        if long_url in self.reverse_map:
            del self.reverse_map[long_url]
        
        return True
    
    def cleanup_expired(self):
        """Remove expired URLs"""
        now = datetime.now()
        expired = []
        
        for code, data in self.url_map.items():
            if data['expiry'] and now > data['expiry']:
                expired.append(code)
        
        for code in expired:
            long_url = self.url_map[code]['long']
            del self.url_map[code]
            if long_url in self.reverse_map:
                del self.reverse_map[long_url]
        
        return len(expired)

def main():
    print("=== URL Shortener Backend ===\n")
    
    shortener = URLShortener()
    current_ip = "192.168.1.100"
    
    print("Commands:")
    print("  shorten <url> [custom] [hours]  - Shorten URL")
    print("  expand <code>                   - Expand short URL")
    print("  analytics <code>                - View analytics")
    print("  list                            - List all URLs")
    print("  delete <code>                   - Delete short URL")
    print("  cleanup                         - Remove expired URLs")
    print("  setip <ip>                      - Set current IP")
    print("  ratelimit <max>                 - Set rate limit")
    print("  help                            - Show examples")
    print("  exit                            - Quit\n")
    
    while True:
        try:
            cmd = input("url> ").strip()
            
            if not cmd:
                continue
            
            parts = cmd.split()
            command = parts[0]
            
            if command == 'exit':
                break
            
            elif command == 'shorten' and len(parts) >= 2:
                long_url = parts[1]
                custom = parts[2] if len(parts) > 2 and not parts[2].isdigit() else None
                hours = int(parts[-1]) if len(parts) > 2 and parts[-1].isdigit() else None
                
                code, msg = shortener.shorten(long_url, custom, hours, current_ip)
                if code:
                    print(f"Short URL: {code}")
                    if hours:
                        print(f"Expires in: {hours} hours")
                    print(f"Status: {msg}\n")
                else:
                    print(f"Error: {msg}\n")
            
            elif command == 'expand' and len(parts) >= 2:
                short_code = parts[1]
                long_url, msg = shortener.expand(short_code, current_ip)
                if long_url:
                    print(f"Long URL: {long_url}")
                    print(f"Status: {msg}\n")
                else:
                    print(f"Error: {msg}\n")
            
            elif command == 'analytics' and len(parts) >= 2:
                short_code = parts[1]
                analytics = shortener.get_analytics(short_code)
                if analytics:
                    print(f"Analytics for: {analytics['short_code']}")
                    print(f"  Long URL: {analytics['long_url']}")
                    print(f"  Created: {analytics['created']}")
                    print(f"  Expiry: {analytics['expiry']}")
                    print(f"  Total Clicks: {analytics['total_clicks']}")
                    print(f"  Recent Clicks: {analytics['recent_clicks']}")
                    print(f"  Unique IPs: {analytics['unique_ips']}\n")
                else:
                    print("Short URL not found\n")
            
            elif command == 'list':
                urls = shortener.list_all()
                if urls:
                    print(f"Total URLs: {len(urls)}")
                    for code in urls:
                        data = shortener.url_map[code]
                        expiry = f"expires {data['expiry'].strftime('%H:%M:%S')}" if data['expiry'] else "no expiry"
                        print(f"  {code} -> {data['long']} ({data['clicks']} clicks, {expiry})")
                    print()
                else:
                    print("No URLs stored\n")
            
            elif command == 'delete' and len(parts) >= 2:
                short_code = parts[1]
                if shortener.delete(short_code):
                    print(f"Deleted: {short_code}\n")
                else:
                    print("Short URL not found\n")
            
            elif command == 'cleanup':
                count = shortener.cleanup_expired()
                print(f"Removed {count} expired URLs\n")
            
            elif command == 'setip' and len(parts) >= 2:
                current_ip = parts[1]
                print(f"Current IP set to: {current_ip}\n")
            
            elif command == 'ratelimit' and len(parts) >= 2:
                shortener.rate_limit_max = int(parts[1])
                print(f"Rate limit set to: {shortener.rate_limit_max} requests/minute\n")
            
            elif command == 'help':
                print("Examples:")
                print("  shorten https://example.com")
                print("  shorten https://example.com mycode")
                print("  shorten https://example.com 24")
                print("  shorten https://example.com mycode 48")
                print("  expand abc123")
                print("  analytics abc123")
                print("  list")
                print("  delete abc123")
                print("  cleanup")
                print("  setip 192.168.1.50")
                print("  ratelimit 20\n")
            
            else:
                print("Invalid command. Type 'help' for examples.\n")
                
        except KeyboardInterrupt:
            print("\n\nExiting...")
            break
        except Exception as e:
            print(f"Error: {e}\n")

if __name__ == '__main__':
    main()

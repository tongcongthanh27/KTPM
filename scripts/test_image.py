import urllib.request
import urllib.parse
import re

def get_image(query):
    url = "https://images.search.yahoo.com/search/images?p=" + urllib.parse.quote(query)
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    try:
        html = urllib.request.urlopen(req).read().decode('utf-8')
        # Yahoo images usually have src='...' or data-src='...'
        # Let's look for img tags with src
        matches = re.findall(r"<img[^>]+src='([^']+)'", html)
        for m in matches:
            if m.startswith('http') and 'yimg.com' in m:
                return m
    except Exception as e:
        print(f"Error: {e}")
    return None

if __name__ == '__main__':
    print("Test:", get_image("Laptop Apple MacBook Air 13 inch M1 2020"))

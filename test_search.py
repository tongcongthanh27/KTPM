import urllib.request, urllib.error
req = urllib.request.Request('http://localhost:8000/api/search/search/image?limit=10', data=b'--boundary\r\nContent-Disposition: form-data; name="file"; filename="test.jpg"\r\nContent-Type: image/jpeg\r\n\r\n' + b'\xff\xd8\xff\xe0' + b'x'*100 + b'\r\n--boundary--\r\n', headers={'Content-Type':'multipart/form-data; boundary=boundary'})
try:
    print(urllib.request.urlopen(req).read().decode())
except urllib.error.HTTPError as e:
    print('HTTPError:', e.code, e.read().decode())

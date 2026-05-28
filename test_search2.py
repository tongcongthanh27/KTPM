import requests
with open('d:\\HOCTAP\\KTPM\\tieuluan\\e-com_btl\\evaluation_plots.png', 'rb') as f:
    r = requests.post('http://localhost:8000/api/search/search/image?limit=5', files={'file': f})
    print(r.status_code, r.text)

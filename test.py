import requests

url = "http://localhost:8000/internal/process"
payload = {
    "request_text": "Bonjour, je suis Ahmed Benali et je souhaite poser une demande de congé du 15 juillet au 2 août 2025. J'ai informé mon manager il y a 3 semaines.",
    "department": "HR"
}
headers = {"Content-Type": "application/json"}

try:
    response = requests.post(url, json=payload)
    print(response.json())
except Exception as e:
    print(e)

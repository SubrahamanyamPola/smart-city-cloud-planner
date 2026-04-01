from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from typing import List

app = FastAPI(title='Partner Local Tips API', version='1.0.0')
app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)

BASE_TIPS = {
    'food': 'Check the highest-rated local market or street-food area.',
    'nature': 'Pick one outdoor park or coastal walk for the best daylight window.',
    'culture': 'Visit a museum or heritage site before peak hours.',
    'shopping': 'Compare local independent shops before going to larger chains.',
    'nightlife': 'Keep transport options ready before late events end.',
}


@app.get('/health')
def health():
    return {'status': 'ok', 'service': 'mock-classmate'}


@app.get('/api/local-tips')
def local_tips(city: str = Query(...), interests: str = Query('')):
    items: List[str] = [item.strip().lower() for item in interests.split(',') if item.strip()]
    tips = [BASE_TIPS[item] for item in items if item in BASE_TIPS]
    if not tips:
        tips = [
            f'Start with a central walking route in {city}.',
            f'Ask locals in {city} for one hidden gem recommendation.',
        ]
    tips.append(f'Partner API suggestion: reserve at least one flexible slot in your {city} plan.')
    return {'service_name': 'Partner Local Tips API', 'tips': tips}

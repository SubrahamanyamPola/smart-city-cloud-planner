from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from queue import Queue, Empty
from threading import Thread, Lock
from uuid import uuid4
from typing import Dict, Any, List
import os
import time
import requests

app = FastAPI(title='Smart City Cloud Planner API', version='1.0.0')

app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)

job_queue: Queue = Queue()
job_store: Dict[str, Dict[str, Any]] = {}
store_lock = Lock()

CLASSMATE_SERVICE_URL = os.getenv('CLASSMATE_SERVICE_URL', 'http://mock-classmate:8002/api/local-tips')
WEATHER_TIMEOUT = 10


class PlanRequest(BaseModel):
    city: str = Field(..., min_length=2, max_length=60)
    interests: List[str] = Field(default_factory=list)
    budget_eur: float = Field(..., gt=0)
    days: int = Field(..., ge=1, le=10)


def fetch_json(url: str, params: Dict[str, Any] | None = None) -> Any:
    response = requests.get(url, params=params, timeout=WEATHER_TIMEOUT)
    response.raise_for_status()
    return response.json()


def geocode_city(city: str) -> Dict[str, Any]:
    payload = fetch_json(
        'https://geocoding-api.open-meteo.com/v1/search',
        {'name': city, 'count': 1, 'language': 'en', 'format': 'json'},
    )
    results = payload.get('results') or []
    if not results:
        raise HTTPException(status_code=404, detail=f'City not found: {city}')
    return results[0]


def fetch_weather(lat: float, lon: float) -> Dict[str, Any]:
    payload = fetch_json(
        'https://api.open-meteo.com/v1/forecast',
        {
            'latitude': lat,
            'longitude': lon,
            'current': 'temperature_2m,relative_humidity_2m,weather_code,wind_speed_10m',
            'daily': 'temperature_2m_max,temperature_2m_min,precipitation_sum',
            'forecast_days': 3,
            'timezone': 'auto',
        },
    )
    current = payload.get('current', {})
    daily = payload.get('daily', {})
    return {
        'current': current,
        'summary': {
            'max_temp_next_3_days': daily.get('temperature_2m_max', []),
            'min_temp_next_3_days': daily.get('temperature_2m_min', []),
            'precipitation_sum': daily.get('precipitation_sum', []),
        },
    }


def fetch_country(country_code: str) -> Dict[str, Any]:
    payload = fetch_json(f'https://restcountries.com/v3.1/alpha/{country_code}')
    country = payload[0]
    return {
        'country': country.get('name', {}).get('common'),
        'capital': country.get('capital', ['Unknown'])[0],
        'population': country.get('population'),
        'currency': ', '.join(country.get('currencies', {}).keys()) or 'N/A',
        'region': country.get('region'),
        'flag': country.get('flag', ''),
    }


def fetch_classmate_tips(city: str, interests: List[str]) -> Dict[str, Any]:
    try:
        payload = fetch_json(CLASSMATE_SERVICE_URL, {'city': city, 'interests': ','.join(interests)})
        return payload
    except Exception:
        # graceful fallback so the app still runs during demo
        return {
            'service_name': 'Fallback Partner Tips API',
            'tips': [
                f'Explore a local neighbourhood in {city} during daylight hours.',
                'Use public transport passes to control spending.',
                'Check event times before travelling.',
            ],
            'note': 'Configured classmate service was unavailable; fallback tips were returned.',
        }


def score_city(weather: Dict[str, Any], budget_eur: float, days: int, interests: List[str]) -> Dict[str, Any]:
    temperature = weather['current'].get('temperature_2m', 18)
    wind = weather['current'].get('wind_speed_10m', 10)
    rain = sum(weather['summary'].get('precipitation_sum', [0]))
    comfort = max(0, 100 - abs(22 - temperature) * 3 - wind - rain * 2)
    budget_fit = min(100, (budget_eur / max(days, 1)) * 2)
    interest_bonus = min(15, len(interests) * 4)
    score = round(comfort * 0.6 + budget_fit * 0.25 + interest_bonus, 2)
    return {
        'comfort_score': round(comfort, 2),
        'budget_fit_score': round(budget_fit, 2),
        'overall_score': score,
        'recommendation': 'Strong match' if score >= 70 else 'Moderate match' if score >= 50 else 'Plan carefully',
    }


def build_itinerary(city: str, days: int, interests: List[str]) -> List[Dict[str, str]]:
    itinerary = []
    picks = interests or ['sightseeing', 'food', 'culture']
    for day in range(1, days + 1):
        interest = picks[(day - 1) % len(picks)]
        itinerary.append(
            {
                'day': f'Day {day}',
                'morning': f'Visit a popular {interest} spot in {city}.',
                'afternoon': f'Use your planner dashboard to compare weather-safe activities for {interest}.',
                'evening': f'Finish with a budget-friendly local experience in {city}.',
            }
        )
    return itinerary


def worker() -> None:
    while True:
        try:
            job_id, request_data = job_queue.get(timeout=1)
        except Empty:
            continue
        try:
            city_info = geocode_city(request_data['city'])
            weather = fetch_weather(city_info['latitude'], city_info['longitude'])
            country = fetch_country(city_info['country_code'])
            partner_tips = fetch_classmate_tips(request_data['city'], request_data['interests'])
            score = score_city(weather, request_data['budget_eur'], request_data['days'], request_data['interests'])
            itinerary = build_itinerary(request_data['city'], request_data['days'], request_data['interests'])
            result = {
                'status': 'completed',
                'input': request_data,
                'city_profile': {
                    'city': city_info['name'],
                    'country_code': city_info['country_code'],
                    'latitude': city_info['latitude'],
                    'longitude': city_info['longitude'],
                    'timezone': city_info.get('timezone'),
                },
                'country_info': country,
                'weather': weather,
                'partner_tips': partner_tips,
                'analysis': score,
                'itinerary': itinerary,
                'processed_at': time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime()),
            }
        except HTTPException as exc:
            result = {'status': 'failed', 'error': exc.detail}
        except Exception as exc:
            result = {'status': 'failed', 'error': f'Unexpected processing error: {exc}'}

        with store_lock:
            job_store[job_id] = result
        job_queue.task_done()


@app.on_event('startup')
def startup_event() -> None:
    Thread(target=worker, daemon=True).start()


@app.get('/health')
def health() -> Dict[str, str]:
    return {'status': 'ok', 'service': 'backend'}


@app.post('/api/plan')
def submit_plan(request: PlanRequest) -> Dict[str, str]:
    job_id = str(uuid4())
    with store_lock:
        job_store[job_id] = {'status': 'queued'}
    job_queue.put((job_id, request.model_dump()))
    return {'job_id': job_id, 'status': 'queued'}


@app.get('/api/plan/{job_id}')
def get_plan(job_id: str) -> Dict[str, Any]:
    with store_lock:
        job = job_store.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail='Job not found')
    return job

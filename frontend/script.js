const BACKEND = window.location.origin.replace(':8000', ':8001');
const form = document.getElementById('planForm');
const statusBox = document.getElementById('statusBox');
const results = document.getElementById('results');

function checkedInterests() {
  return [...document.querySelectorAll('.chips input:checked')].map(el => el.value);
}

function renderPlan(data) {
  const tips = (data.partner_tips?.tips || []).map(t => `<li>${t}</li>`).join('');
  const itinerary = (data.itinerary || []).map(item => `
    <div class="card">
      <h3>${item.day}</h3>
      <p><strong>Morning:</strong> ${item.morning}</p>
      <p><strong>Afternoon:</strong> ${item.afternoon}</p>
      <p><strong>Evening:</strong> ${item.evening}</p>
    </div>`).join('');

  results.innerHTML = `
    <div class="card">
      <div class="tag">${data.analysis.recommendation}</div>
      <h3>${data.city_profile.city}, ${data.country_info.country} ${data.country_info.flag || ''}</h3>
      <p>Timezone: ${data.city_profile.timezone || 'N/A'} | Capital: ${data.country_info.capital}</p>
      <div class="metrics">
        <div class="metric"><span>Overall Score</span><strong>${data.analysis.overall_score}</strong></div>
        <div class="metric"><span>Comfort</span><strong>${data.analysis.comfort_score}</strong></div>
        <div class="metric"><span>Budget Fit</span><strong>${data.analysis.budget_fit_score}</strong></div>
      </div>
    </div>
    <div class="card">
      <h3>Current Weather</h3>
      <p>Temperature: ${data.weather.current.temperature_2m}°C</p>
      <p>Humidity: ${data.weather.current.relative_humidity_2m}%</p>
      <p>Wind Speed: ${data.weather.current.wind_speed_10m} km/h</p>
    </div>
    <div class="card">
      <h3>Partner API Tips</h3>
      <ul>${tips}</ul>
    </div>
    <div class="card">
      <h3>Suggested Itinerary</h3>
      ${itinerary}
    </div>
  `;
}

async function pollJob(jobId) {
  for (let i = 0; i < 20; i += 1) {
    const response = await fetch(`${BACKEND}/api/plan/${jobId}`);
    const data = await response.json();
    if (data.status === 'completed') {
      statusBox.textContent = `Plan completed at ${data.processed_at}`;
      renderPlan(data);
      return;
    }
    if (data.status === 'failed') {
      statusBox.textContent = `Processing failed: ${data.error}`;
      return;
    }
    statusBox.textContent = `Processing request... queue attempt ${i + 1}`;
    await new Promise(resolve => setTimeout(resolve, 1200));
  }
  statusBox.textContent = 'Still processing. Please try again in a few seconds.';
}

form.addEventListener('submit', async (event) => {
  event.preventDefault();
  statusBox.textContent = 'Submitting request...';
  results.innerHTML = 'Working on your cloud-generated plan...';

  const payload = {
    city: document.getElementById('city').value,
    budget_eur: Number(document.getElementById('budget').value),
    days: Number(document.getElementById('days').value),
    interests: checkedInterests(),
  };

  const response = await fetch(`${BACKEND}/api/plan`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });

  const data = await response.json();
  if (!response.ok) {
    statusBox.textContent = `Request failed: ${data.detail || 'Unknown error'}`;
    return;
  }
  await pollJob(data.job_id);
});

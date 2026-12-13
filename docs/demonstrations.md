# Deployed agent demonstrations

Run each prompt against the deployed Agent Bricks agent, not only against the
MCP server directly. Record the actual tool calls and results returned by that
run. If location resolution causes retries, include each actual call. Do not
replace missing evidence with an expected or reconstructed result. Remove
credentials or other secrets before saving output.

## 1. Current weather

**Prompt**

> What is the current weather in Porto, Portugal?

**Actual tool call(s) and result(s)**

```
get_current_weather({
  "location": "Porto, Porto District, Portugal"
})
```

```
get_current_weather
{"ok":true,"location":{"name":"Porto","admin1":"Porto District","country":"Portugal","latitude":41.1485,"longitude":-8.61097,"timezone":"Europe/Lisbon"},"observed_at":"2026-12-08T20:45","temperature_c":9.3,"temperature_f":48.7,"conditions":"Mainly clear","humidity_percent":91.0,"wind_speed_kmh":5.9}
```

**Final answer**

**Current weather for Porto, Porto District, Portugal (observed 2026‑12‑08 20:45 local time)**  

- **Temperature:** 9.3 °C / 48.7 °F  
- **Conditions:** Mainly clear  
- **Humidity:** 91 %  
- **Wind:** 5.9 km/h  

Let me know if you’d like a forecast or any travel‑related advice (umbrella, jacket, etc.) for a specific date.

**Verification**

- [x] Ran against the deployed Agent Bricks agent.
- [x] Confirmed `get_current_weather` was called and the answer matches its result.

## 2. Multi-day forecast

**Prompt**

> Give me a 3-day forecast for Wellington, New Zealand.

**Actual tool call(s) and result(s)**

```
get_forecast({
  "location": "Wellington, New Zealand",
  "days": 3
})
```

```
get_forecast
{"ok":true,"location":{"name":"Wellington","admin1":"Wellington Region","country":"New Zealand","latitude":-41.28664,"longitude":174.77557,"timezone":"Pacific/Auckland"},"forecast":[{"date":"2026-12-09","high_c":18.2,"high_f":64.8,"low_c":12.8,"low_f":55.0,"precipitation_probability_percent":7.0,"conditions":"Overcast"},{"date":"2026-12-10","high_c":18.6,"high_f":65.5,"low_c":14.8,"low_f":58.6,"precipitation_probability_percent":100.0,"conditions":"Dense drizzle"},{"date":"2026-12-11","high_c":18.2,"high_f":64.8,"low_c":15.1,"low_f":59.2,"precipitation_probability_percent":12.0,"conditions":"Overcast"}]}
```

**Final answer**

The 3-day forecast for Wellington, New Zealand is as follows:

    On 2026-12-09, the high will be 18.2°C (64.8°F) and the low will be 12.8°C (55.0°F) with a 7% chance of precipitation. Conditions will be overcast.
    On 2026-12-10, the high will be 18.6°C (65.5°F) and the low will be 14.8°C (58.6°F) with a 100% chance of precipitation. Conditions will be dense drizzle.
    On 2026-12-11, the high will be 18.2°C (64.8°F) and the low will be 15.1°C (59.2°F) with a 12% chance of precipitation. Conditions will be overcast.

Wellington, New Zealand.

**Verification**

- [x] Ran against the deployed Agent Bricks agent.
- [x] Confirmed `get_forecast` was called with `days: 3`.
- [x] Confirmed the answer covers all three returned local dates.

## 3. Umbrella and jacket recommendation

**Prompt**

> Should I bring an umbrella or jacket in Berlin, Germany tomorrow?

**Actual tool call(s) and result(s)**

```
get_travel_recommendation({
  "location": "Berlin, Germany",
  "date": "2026-12-09"
})
```

```
get_travel_recommendation
{"ok":true,"location":{"name":"Berlin","admin1":"State of Berlin","country":"Germany","latitude":52.52437,"longitude":13.41053,"timezone":"Europe/Berlin"},"date":"2026-12-09","umbrella_recommended":true,"jacket_recommended":true,"evidence":{"precipitation_probability_percent":100.0,"umbrella_threshold_percent":40,"high_temperature_c":6.7,"high_temperature_f":44.1,"low_temperature_c":0.1,"low_temperature_f":32.2,"jacket_threshold_c":15.0,"jacket_threshold_f":59.0,"jacket_max_high_c":23.0,"jacket_max_high_f":73.4},"limitations":[]}
```

**Final answer**

For Berlin, Germany, on 2026-12-09, it is recommended to bring both an umbrella and a jacket.

The forecast indicates a 100% chance of precipitation, exceeding the 40% threshold for umbrella recommendation. 

The low temperature is 0.1°C (32.2°F), which is below 15°C (59°F), and the high is 6.7°C (44.1°F), which is below 23°C (73.4°F), meeting the criteria for jacket recommendation.

Berlin, Germany (State of Berlin).

**Verification**

- [x] Ran against the deployed Agent Bricks agent.
- [x] Confirmed `get_travel_recommendation` was called for the requested local date.
- [x] Confirmed the answer's location, forecast facts, and recommendations match the result.
- [x] Location-resolution evidence: the tool resolved the named `Berlin, Germany`
  to `Berlin, State of Berlin, Germany`, and the final answer explicitly names
  the resolved region.

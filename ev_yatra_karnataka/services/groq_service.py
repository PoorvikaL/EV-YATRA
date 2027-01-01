import os
from groq import Groq, APIStatusError, APIConnectionError, RateLimitError

DEFAULT_MODEL = "openai/gpt-oss-20b"

def _call_groq(key, messages, temperature=0.25):
    client = Groq(api_key=key)
    model_id = os.getenv("GROQ_MODEL", DEFAULT_MODEL)
    try:
        response = client.chat.completions.create(
            model=model_id,
            temperature=temperature,
            messages=messages,
        )
        return response.choices[0].message.content or "I couldn't generate a response. Please try again."
    except RateLimitError:
        return "Groq's rate limit has been reached. Please wait a little and try again."
    except APIConnectionError:
        return "I couldn't connect to Groq. Please check your internet connection."
    except APIStatusError as exc:
        if exc.status_code == 404:
            return (
                f"Groq cannot access model '{model_id}'. Check GROQ_MODEL in your .env file "
                "and choose an available model from https://console.groq.com/docs/models."
            )
        return f"Groq API error (HTTP {exc.status_code}): {exc}"

def _trip_context(brand, model, connector, battery, origin, destination,
                  distance, range_now, stations):
    station_text = "\n".join(
        f"- {s.get('name', 'EV station')}: {s.get('address', 'Address not provided')}"
        for s in stations[:15]
    ) or "No charging-station results were returned."
    range_text = f"{range_now:.1f} km" if range_now is not None else "Not available: exact vehicle variant is not in the verified vehicle dataset."
    return (
        f"Vehicle: {brand} {model}\nConnector selected by user: {connector}\n"
        f"Current battery: {battery}%\nTrip: {origin} to {destination}\n"
        f"Route distance: {distance:.1f} km\nEstimated remaining range: {range_text}\n"
        f"Candidate charging station results:\n{station_text}\n"
    )

def summarize(key, brand, model, connector, battery, origin, destination,
              distance, range_now, stations):
    context = _trip_context(
        brand, model, connector, battery, origin, destination, distance, range_now, stations
    )
    return _call_groq(key, [
        {
            "role": "system",
            "content": (
                "You are EV Yatra, a cautious EV road-trip assistant for Karnataka, India. "
                "Summarize the user's trip using only the supplied facts. If range is unavailable, "
                "say the exact vehicle variant is not in the verified dataset and do not estimate "
                "or invent it. Never claim station availability, connector compatibility, charging "
                "power or prices unless verified. Google Places results are candidate locations only."
            )
        },
        {"role": "user", "content": context + "\nExplain the trip and what the user should consider."}
    ])

def answer_question(key, chat_history, trip_context):
    context = _trip_context(
        trip_context.get("brand"), trip_context.get("model"), trip_context.get("connector"),
        trip_context.get("battery"), trip_context.get("origin"), trip_context.get("destination"),
        trip_context.get("distance_km"), trip_context.get("range_now_km"),
        trip_context.get("stations", [])
    )
    messages = [
        {
            "role": "system",
            "content": (
                "You are EV Yatra, a helpful conversational assistant for electric-vehicle road "
                "trips in Karnataka, India. Answer follow-up questions naturally. Use the trip "
                "context when relevant and distinguish known facts from general guidance. Never "
                "invent live charger availability, connector compatibility, charging power, prices "
                "or station details. If vehicle range is unavailable, explain that the exact variant "
                "is not in the verified dataset. Do not guess a range. If a question requires live "
                "traffic or live charger status, say this app does not currently provide it."
            )
        },
        {"role": "system", "content": "Current trip context:\n" + context}
    ]
    messages.extend(chat_history[-12:])
    return _call_groq(key, messages, temperature=0.3)

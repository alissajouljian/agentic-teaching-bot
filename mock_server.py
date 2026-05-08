from flask import Flask, request, jsonify
import logging

app = Flask(__name__)
# Suppress flask logging to keep terminal clean
log = logging.getLogger('werkzeug')
log.setLevel(logging.ERROR)

@app.route('/v1/chat/completions', methods=['POST'])
def chat():
    data = request.json
    messages = data.get("messages", [])
    prompt = messages[-1]["content"] if messages else ""
    
    # Simple logic to return relevant-looking mock responses
    if "summary" in prompt.lower() or "concepts" in prompt.lower():
        resp = "## Lecture Summary\nThis lecture introduces NLP fundamentals.\n## Main Concepts\n- Tokenisation [Slide 2]\n- Language Models [Slide 5]\n## Prerequisites\n- Basic Python"
    elif "plan" in prompt.lower():
        resp = "## Learning Objectives\n1. Understand NLP basics.\n## Timed Plan\n- 0-10m: Intro\n- 10-40m: Content\n- 40-60m: Exercise"
    elif "research" in prompt.lower() or "resource" in prompt.lower():
        resp = "1. [Stanford NLP](https://nlp.stanford.edu) - High relevance.\n2. [NLTK Book](https://nltk.org) - Good for basics."
    elif "revise" in prompt.lower() or "quality" in prompt.lower():
        resp = "## Quality Assessment\nThe plan is realistic and well-grounded."
    else:
        resp = "Dear Colleague,\n\nPlease find the lesson plan attached.\n\nBest regards,\nTeaching Assistant"
        
    return jsonify({
        "choices": [{
            "message": {
                "role": "assistant",
                "content": resp
            }
        }]
    })

@app.route('/v1/models', methods=['GET'])
def models():
    return jsonify({"data": [{"id": "mock-model"}]})

if __name__ == "__main__":
    print("Mock LLM Server starting on http://localhost:8000...")
    app.run(port=8000)

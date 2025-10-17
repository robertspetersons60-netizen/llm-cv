import os
import json
import google.generativeai as genai



genai.configure(api_key="<API_KEY>")


# --- Helper Functions ---
def load_text_file(path):
    """Load and return the text content of a file."""
    with open(path, "r", encoding="utf-8") as file:
        return file.read()


def evaluate_cv(job_text, cv_text, prompt_template):
    """Send the prompt to Gemini and return parsed JSON evaluation."""
    # Proper template substitution
    prompt = (
        prompt_template
        .replace("{{JOB_DESCRIPTION}}", job_text)
        .replace("{{CANDIDATE_CV}}", cv_text)
    )

    settings = {
        "temperature": 0.2,
        "top_p": 1,
        "top_k": 1,
        "max_output_tokens": 100000,
        "response_mime_type": "application/json",
    }

    model = genai.GenerativeModel(
        model_name="gemini-2.5-flash",
        generation_config=settings,
    )

    print("⏳ Generating evaluation with Gemini...")
    result = model.generate_content(prompt)

    if not hasattr(result, "text") or not result.text:
        print("⚠️ Gemini returned no content.")
        return None

    try:
        return json.loads(result.text)
    except json.JSONDecodeError:
        print("⚠️ Could not parse Gemini response as JSON. Raw output:")
        print(result.text)
        return None


def write_json_file(data, output_path):
    """Save a Python dictionary to a JSON file."""
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)


def write_markdown_report(data, output_path):
    """Create a Markdown report file from evaluation data."""
    md = [
        "# CV Evaluation Report",
        "",
        f"## Overall Match Score: {data['match_score']}/100",
        "",
        f"### Verdict: {data['verdict'].title()}",
        "",
        "---",
        "",
        "### Summary",
        data["summary"],
        "",
        "---",
        "",
        "### Strengths",
    ]
    md.extend(f"- {s}" for s in data["strengths"])

    md.append("\n---\n\n### Missing Requirements")
    md.extend(f"- {req}" for req in data["missing_requirements"])

    with open(output_path, "w", encoding="utf-8") as f:
        f.write("\n".join(md))


# --- Main Routine ---
def process_all_cvs():
    """Evaluate all CVs and generate reports."""
    os.makedirs("outputs", exist_ok=True)

    job_file = "sample_inputs/jd.txt"
    prompt_file = "prompt.md"
    cv_files = [
        "sample_inputs/cv1.txt",
        "sample_inputs/cv2.txt",
        "sample_inputs/cv3.txt",
    ]

    try:
        job_description = load_text_file(job_file)
        prompt_template = load_text_file(prompt_file)
    except FileNotFoundError as e:
        print(f"❌ Required file missing: {e.filename}")
        return

    for idx, cv_path in enumerate(cv_files, start=1):
        print(f"\n--- 📝 Processing {cv_path} ---")
        try:
            cv_text = load_text_file(cv_path)
        except FileNotFoundError:
            print(f"⚠️ CV file {cv_path} not found. Skipping.")
            continue

        evaluation = evaluate_cv(job_description, cv_text, prompt_template)
        if not evaluation:
            print(f"⚠️ Skipping {cv_path} due to invalid response.")
            continue

        json_path = f"outputs/cv{idx}.json"
        md_path = f"outputs/cv{idx}_report.md"

        try:
            write_json_file(evaluation, json_path)
            print(f"✅ JSON saved: {json_path}")

            write_markdown_report(evaluation, md_path)
            print(f"✅ Markdown report saved: {md_path}")
        except Exception as err:
            print(f"❌ Error saving outputs for {cv_path}: {err}")

    print("\n✅ All CVs have been processed.")


if __name__ == "__main__":
    process_all_cvs()

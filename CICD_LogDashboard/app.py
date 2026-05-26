from flask import Flask, request, render_template, jsonify, send_file, render_template, make_response
from fpdf import FPDF
import pdfkit
import os
import json
import requests
from glob import glob
from flask import send_file
from collections import defaultdict
from requests.auth import HTTPBasicAuth
from markdown import markdown

app = Flask(__name__)
BUILD_DIR = 'data/builds'
os.makedirs(BUILD_DIR, exist_ok=True)

path_wkhtmltopdf = r'C:'
config = pdfkit.configuration(wkhtmltopdf=path_wkhtmltopdf)


JENKINS_BASE_URL = "https://surely-eager-seasnail.ngrok-free.app"
JENKINS_USER = ""
JENKINS_API_TOKEN = ""

with open('vuln_map.json', 'r', encoding='utf-8') as f:
    VULNMAP = json.load(f)

@app.route('/')
def home():
    return '<h2>CI/CD Build Dashboard</h2><p>Use /builds/&lt;job_name&gt;/&lt;build_number&gt; to view build log.</p>'

@app.route('/download-pdf/<job_name>/<int:build_number>')
def download_pdf(job_name, build_number):
    html = render_template("build_log.html", data={
        "job_name": job_name,
        "build_number": build_number,

    })

    pdf = pdfkit.from_string(html, False, configuration=config)

    response = make_response(pdf)
    response.headers['Content-Type'] = 'application/pdf'
    response.headers['Content-Disposition'] = f'attachment; filename=report_{job_name}_{build_number}.pdf'
    return response


@app.route('/cheatsheets')
def cheatsheet_list():
    cheatsheet_dir = os.path.join("CheatSheetSeries", "cheatsheets")
    md_files = [f for f in os.listdir(cheatsheet_dir) if f.endswith(".md")]
    return render_template("cheatsheet_list.html", files=md_files)

@app.route('/cheatsheets/view/<filename>')
def view_cheatsheet(filename):
    from markdown import markdown
    cheatsheet_path = os.path.join("CheatSheetSeries", "cheatsheets", filename)
    if not os.path.isfile(cheatsheet_path):
        return "Not found", 404

    with open(cheatsheet_path, encoding="utf-8") as f:
        content = markdown(f.read(), extensions=['extra', 'toc'])
    return render_template("cheatsheet_viewer.html", html=content, title=filename)


@app.route('/api/report', methods=['POST'])
def receive_report():
    data = request.json
    build_id = f"{data['job_name']}_{data['build_number']}"
    file_path = os.path.join(BUILD_DIR, f"{build_id}.json")
    with open(file_path, 'w') as f:
        json.dump(data, f, indent=2)
    return jsonify({"status": "saved", "url": f"/builds/{data['job_name']}/{data['build_number']}"})

@app.route('/builds/<job_name>/<int:build_number>')
def view_log(job_name, build_number):
    build_id = f"{job_name}_{build_number}"
    file_path = os.path.join(BUILD_DIR, f"{build_id}.json")
    if not os.path.exists(file_path):
        return "Build log not found.", 404

    with open(file_path) as f:
        data = json.load(f)

    log_url = f"{JENKINS_BASE_URL}/job/{job_name}/{build_number}/logText/progressiveText?start=0"
    sarif_url = f"{JENKINS_BASE_URL}/job/{job_name}/{build_number}/execution/node/3/ws/codeql-results.sarif"

    try:
        log_res = requests.get(log_url, auth=HTTPBasicAuth(JENKINS_USER, JENKINS_API_TOKEN))
        data['log'] = log_res.text if log_res.status_code == 200 else f"[!] Log error {log_res.status_code}"
    except Exception as e:
        data['log'] = f"[!] Error fetching log: {str(e)}"

    # SARIF
    sarif_results = []
    try:
        sarif_res = requests.get(sarif_url, auth=HTTPBasicAuth(JENKINS_USER, JENKINS_API_TOKEN))
        if sarif_res.status_code == 200:
            sarif_json = sarif_res.json()
            for run in sarif_json.get("runs", []):
                rules = {
                    rule.get("id"): rule
                    for rule in run.get("tool", {}).get("driver", {}).get("rules", [])
                }
                for result in run.get("results", []):
                    message = result.get("message", {}).get("text", "")
                    level = result.get("level", "warning")
                    rule_id = result.get("ruleId", "unknown")

                    rule_info = rules.get(rule_id, {})
                    rule_name = rule_info.get("name", "Unknown rule")
                    precision = rule_info.get("precision", "unspecified")

                    location = result.get("locations", [{}])[0].get("physicalLocation", {})
                    file = location.get("artifactLocation", {}).get("uri", "Unknown")
                    region = location.get("region", {})
                    start_line = region.get("startLine", "N/A")

                    vuln_info = VULNMAP.get(rule_id, {})

                    sarif_results.append({
                        "message": message,
                        "level": level,
                        "file": file,
                        "line": start_line,
                        "ruleId": rule_id,
                        "ruleName": rule_name,
                        "precision": precision,
                        "vuln": vuln_info
                    })
        else:
            data['sarif_error'] = f"[!] SARIF fetch error {sarif_res.status_code}"
    except Exception as e:
        data['sarif_error'] = f"[!] Error parsing SARIF: {str(e)}"

    # OWASP Dependency-Check
    owasp_results = []
    owasp_url = f"{JENKINS_BASE_URL}/job/{job_name}/{build_number}/execution/node/3/ws/dependency-check-report/dependency-check-report.json"
    try:
        owasp_res = requests.get(owasp_url, auth=HTTPBasicAuth(JENKINS_USER, JENKINS_API_TOKEN))
        if owasp_res.status_code == 200:
            owasp_json = owasp_res.json()
            for vuln in owasp_json.get("dependencies", []):
                for v in vuln.get("vulnerabilities", []):
                    owasp_results.append({
                        "file": vuln.get("fileName", "Unknown"),
                        "name": v.get("name"),
                        "severity": v.get("severity"),
                        "description": v.get("description", "")[:300],
                        "cwe": v.get("cwe"),
                        "reference": v.get("references", [{}])[0].get("url", "#")
                    })
        else:
            data['owasp_error'] = f"[!] OWASP report fetch error {owasp_res.status_code}"
    except Exception as e:
        data['owasp_error'] = f"[!] OWASP report error: {str(e)}"

    # Safety Report
    safety_results = []
    safety_url = f"{JENKINS_BASE_URL}/job/{job_name}/{build_number}/execution/node/3/ws/safety-report.json"
    try:
        safety_res = requests.get(safety_url, auth=HTTPBasicAuth(JENKINS_USER, JENKINS_API_TOKEN))
        if safety_res.status_code == 200:
            lines = safety_res.text.splitlines()
            current_vuln = None
            collecting_advisory = False

            for line in lines:
                line = line.strip()
                if line.endswith("vulnerability found]") or line.endswith("vulnerabilities found]"):
                    parts = line.split("[")[0].strip().split("==")
                    if len(parts) == 2:
                        if current_vuln:
                            safety_results.append(current_vuln)
                        pkg, version = parts
                        current_vuln = {
                            "package_name": pkg,
                            "installed_version": version,
                            "advisory": "",
                            "cve": "N/A",
                            "severity": "Unknown",
                            "fixed_version": "Unknown"
                        }
                        collecting_advisory = True
                elif current_vuln:
                    if "CVE-" in line:
                        cve_split = line.split("CVE-")
                        if len(cve_split) > 1:
                            current_vuln["cve"] = "CVE-" + cve_split[1].split()[0].strip(",.")
                    if "Severity" in line:
                        sev_split = line.split("Severity")
                        if len(sev_split) > 1:
                            current_vuln["severity"] = sev_split[1].strip().strip(":").upper()
                    if " to fix" in line and "Update" in line:
                        fixed_split = line.split(" to fix")
                        current_vuln["fixed_version"] = fixed_split[0].split()[-1]
                    if line.startswith("https://data.safetycli.com"):
                        collecting_advisory = False
                        safety_results.append(current_vuln)
                        current_vuln = None
                    elif collecting_advisory:
                        if not line.lower().startswith("update") and not line.startswith("Vuln ID"):
                            current_vuln["advisory"] += line + " "

            if current_vuln:
                safety_results.append(current_vuln)
        else:
            data['safety_error'] = f"[!] Safety report fetch error {safety_res.status_code}"
    except Exception as e:
        data['safety_error'] = f"[!] Safety report error: {str(e)}"
    
    # SQLMap Report
    sqlmap_results = []
    sqlmap_url = f"{JENKINS_BASE_URL}/job/{job_name}/{build_number}/artifact/sqlmap-report.txt"
    try:
        sqlmap_res = requests.get(sqlmap_url, auth=HTTPBasicAuth(JENKINS_USER, JENKINS_API_TOKEN))
        if sqlmap_res.status_code == 200:
            lines = sqlmap_res.text.splitlines()
            entry = {}
            for ln in lines:
                ln = ln.strip()
                if ln.startswith("Parameter:"):
                    if entry:
                        sqlmap_results.append(entry)
                    entry = {"parameter": ln.split("Parameter: ")[1].split(" ")[0]}
                elif ln.startswith("Type:") and entry:
                    entry["technique"] = ln.split("Type: ")[1]
                elif ln.startswith("Payload:") and entry:
                    entry["payload"] = ln.split("Payload: ")[1]
                elif ln.startswith("back-end DBMS:") and entry:
                    entry["dbms"] = ln.split("back-end DBMS: ")[1]
            if entry:
                sqlmap_results.append(entry)
        else:
            data['sqlmap_error'] = f" SQLMap fetch error {sqlmap_res.status_code}"
    except Exception as e:
        data['sqlmap_error'] = f"SQLMap request error: {e}"

    # OWASP ZAP Report
    zap_results = []
    ZAP_JSON_URL = f"{JENKINS_BASE_URL}/job/{job_name}/{build_number}/artifact/zap-report.json"
    
    try:
        headers = {"User-Agent": "Mozilla/5.0"}
        response = requests.get(ZAP_JSON_URL, auth=HTTPBasicAuth(JENKINS_USER, JENKINS_API_TOKEN))
        print("ZAP Status Code:", response.status_code)
        print("ZAP Response Text:", response.text[:200])

        if response.status_code == 200:
            zap_data = response.json()
            sites = zap_data.get("site", [])

            grouped_zap = defaultdict(lambda: {
                "risk": "",
                "desc": "",
                "solution": "",
                "reference": "",
                "pluginid": "",
                "cweid": "",
                "wascid": "",
                "instances": []
            })

            for site in sites:
                for alert in site.get("alerts", []):
                    name = alert.get("name", "")
                    entry = grouped_zap[name]

                    entry["risk"] = alert.get("riskdesc", "")
                    entry["desc"] = alert.get("desc", "")
                    entry["solution"] = alert.get("solution", "")
                    entry["reference"] = alert.get("reference", "")
                    entry["pluginid"] = alert.get("pluginid", "")
                    entry["cweid"] = alert.get("cweid", "")
                    entry["wascid"] = alert.get("wascid", "")

                    for instance in alert.get("instances", []):
                        entry["instances"].append({
                            "url": instance.get("uri", ""),
                            "param": instance.get("param", ""),
                            "attack": instance.get("attack", ""),
                            "evidence": instance.get("evidence", "")
                        })

            zap_results = [{"name": k, **v} for k, v in grouped_zap.items()]

        else:
            data['zap_error'] = f"ZAP fetch error {response.status_code}"
    except Exception as e:
        data['zap_error'] = f"ZAP request error: {e}"
    
    return render_template(
        "build_log.html",
        data=data,
        sarif_results=sarif_results,
        owasp_results=owasp_results,
        safety_results=safety_results,
        sqlmap_results = sqlmap_results,
        zap_results = zap_results,
        zap_error=data.get("zap_error") 
    )

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5050)
from firecrawl import Firecrawl
from pydantic import BaseModel, Field
from typing import List
from pathlib import Path
import json
import os
import sys

def load_env_file(path: Path) -> None:
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip().strip("'\""))

load_env_file(Path(__file__).parent / ".env")

# 1. Initialize
api_key = os.environ.get("FIRECRAWL_API_KEY")
if not api_key:
    print("Error: Set FIRECRAWL_API_KEY in .env or your environment.")
    print("  cp .env.example .env  # then add your key")
    sys.exit(1)

app = Firecrawl(api_key=api_key)

# 2. Schema
class UniversityMSProfile(BaseModel):
    university_name: str = Field(description="Official name of the university")
    program_name: str = Field(description="Name of the Master of Science degree program")
    out_of_state_tuition: str = Field(description="Annual tuition fees or per-credit cost for non-resident/international students if found")
    in_state_tuition: str = Field(description="Annual tuition fees or per-credit cost for resident/international students if found")
    estimated_room_and_board: str = Field(description="Estimated cost for room, board, housing, and insurance if found")
    estimated_housing_expenses: str = Field(description="Estimated cost for room, board, housing, and insurance if found")
    estimated_living_expenses: str = Field(description="Estimated cost for room, board, housing, and insurance if found")
    total_estimated_coa: str = Field(description="Total baseline Cost of Attendance combined if found")
    professor_names: List[str] = Field(description="Names of professors teaching core required courses if found")
    core_required_courses: List[str] = Field(description="Titles or codes of mandatory core classes required to graduate (e.g. CS 5381, Analysis of Algorithms)")
    professor_emails: List[str] = Field(description="Email addresses of professors teaching core required courses if found")
    professor_websites: List[str] = Field(description="Websites of professors teaching core required courses if found")
    professor_research_areas: List[str] = Field(description="Areas of research of professors teaching core required courses if found")
    professor_teaching_areas: List[str] = Field(description="Areas of teaching of professors teaching core required courses if found")
    financial_aid_options: List[str] = Field(description="Types of financial aid available for graduate students if found (e.g. assistantships, scholarships, loans)")
    financial_aid_details: List[str] = Field(description="Details about financial aid options if found (e.g. stipend amounts, application deadlines, eligibility criteria)")
    financial_aid_eligibility: List[str] = Field(description="Eligibility criteria for financial aid if found (e.g. GPA requirements, minimum credits, major requirements)")
    financial_aid_fees: List[str] = Field(description="Fees associated with financial aid if found (e.g. application fees, loan processing fees)")
    financial_aid_contact_info: List[str] = Field(description="Contact information for financial aid if found (e.g. contact email, phone number, website)")
    research_opportunities: List[str] = Field(description="Details about research opportunities for graduate students if found")
    research_opportunity_details: List[str] = Field(description="Details about research opportunities for graduate students if found (e.g. project descriptions, faculty mentors, application process)")
    research_opportunity_eligibility: List[str] = Field(description="Eligibility criteria for research opportunities if found (e.g. GPA requirements, major requirements, application deadlines)")
    research_opportunity_contact_info: List[str] = Field(description="Contact information for research opportunities if found (e.g. contact email, phone number, website)")
    # 3. Use Firecrawl Map to pull all internal links automatically
base_site = "https://www.depts.ttu.edu/cs/"
print(f"Mapping domain structure for {base_site}...")

map_response = app.map(base_site)

# Extract link list from the v2 response object safely
all_links = map_response.links if hasattr(map_response, 'links') else map_response.get('links', [])

# 4. Smart Filter: Grab only pages talking about money or classes
keywords = ["tuition", "cost", "financial", "curriculum", "courses", "grad", "ms-cs", "master of science", "assistantship", "scholarship", "research", "professor", "faculty", "admission", "application", "eligibility", "requirements", "deadlines"]
discovered_urls = []

for link in all_links:
    url = link.url if hasattr(link, "url") else link
    if any(word in url.lower() for word in keywords):
        discovered_urls.append(url)

# Remove duplicates and cap it to the top 5 most relevant pages to save credits
target_urls = list(set(discovered_urls))[:5]

print(f"\n🚀 Discovered {len(target_urls)} targeted sub-links automatically:")
for url in target_urls:
    print(f" - {url}")

# 5. Run the JSON schema compilation loop on discovered targets
compiled_data = {}
print("\nScraping discovered pages...")

for url in target_urls:
    try:
        response = app.scrape(
            url, 
            formats=[{"type": "json", "schema": UniversityMSProfile.model_json_schema()}]
        )
        
        data = response.json
        for key, value in data.items():
            if value and value != [] and value != "":
                compiled_data[key] = value
    except Exception as e:
        print(f"Skipping {url} due to parsing error: {e}")

# 6. Final Data Output
print("\n--- AUTO-DISCOVERED MASTER DATA ---")
print(json.dumps(compiled_data, indent=2))
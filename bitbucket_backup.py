from requests.auth import HTTPBasicAuth
from requests import Session
from dataclasses import dataclass
from datetime import datetime
from csv import writer
from time import sleep
import subprocess
from pathlib import Path

# Derived from: https://bitbucket.org/bbcloud-support-scripts/repository-last-used/src/master/repository_last_used.py

username = 'attlassian_username'
# Generate token https://support.atlassian.com/bitbucket-cloud/docs/create-an-api-token/
# and then copy it here:
token ='TokenFromBitbucket.org'
URL = None

def open_session():
    global URL
    try:
        EMAIL_ADDRESS = username
        BITBUCKET_API_TOKEN = token
        WORKSPACE = "cantada"

        session = Session()
        session.auth = (EMAIL_ADDRESS, BITBUCKET_API_TOKEN)
        URL = f"https://api.bitbucket.org/2.0/repositories/{WORKSPACE}"
    except [ImportError, AttributeError]:
        print(
            'Could not locate one or more attributes within the "env.py" file. '
            "Please follow the readme to ensure that all attributes are present and try again."
        )
        session = None
    return session

@dataclass
class Repo:
    name: str
    url: str    
    
def get_repos(session, page=None):
    global URL
    while True:
        params = {"page": page, "pagelen": 100}
        r = session.get(URL, params=params)
        while r.status_code == 429:
            print("Hit the API rate limit. Sleeping for 10 sec...")
            sleep(10)
            print("Resuming...")
            r = session.get(URL, params=params)
        r_data = r.json()
        for repo in r_data.get("values"):
            for clinks in repo.get("links").get("clone"):
                clone_url = clinks.get("href")
                clone_name = clinks.get("name")
                new_repo = Repo(clone_name, clone_url)
                yield new_repo
        if not r_data.get("next"):
            return
        if page == None:
            page = 1
        page += 1       

def main():
    today = datetime.today().strftime("%Y-%m-%d_%H_%M_%S")
    session = open_session()
    if session:
        with open(f"bitbucket_repos_{today}.csv", "w", newline="") as file:
            writer_object = writer(file)
            for repo in get_repos(session):
                if "ssh" in repo.name:
                    print(f"{repo.name}: {repo.url}")
                    dir_path = Path(Path(repo.url).parts[-1])
                    if dir_path.exists():
                        print(f"fetching in {dir_path}")
                        subprocess.run(["powershell.exe", "-c", f"cd {dir_path}; git fetch;"], check=True)
                    else:
                        subprocess.run(["git", "clone", "--mirror", repo.url], check=True)
                    writer_object.writerow(
                        [
                            repo.url,
                        ]
                    )

    print("Done!")

if __name__ == "__main__":
    main()
    

    
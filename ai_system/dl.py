import requests, zipfile, io, os

URL = "https://universe.roboflow.com/api/v1/roboflow-universe-projects/license-plate-recognition-rxg4e/4/yolov8?api_key=Onsc60vqkJpXX2EjURkh"
print("Downloading...", flush=True)
resp = requests.get(URL)
if resp.status_code != 200:
    print("ERROR:", resp.text)
    exit(1)

print("Extracting...", flush=True)
z = zipfile.ZipFile(io.BytesIO(resp.content))
z.extractall("dataset_roboflow")
print("Done extracting.", flush=True)

from flask import Flask, request, jsonify
from minio import Minio
import os, hashlib

app = Flask(__name__)

# MINIO_* come from container env
endpoint = os.environ.get("MINIO_ENDPOINT","http://minio:9000").replace("http://","").replace("https://","")
client = Minio(endpoint,
               access_key=os.environ.get("MINIO_ACCESS_KEY","miniokey"),
               secret_key=os.environ.get("MINIO_SECRET_KEY","miniosecret"),
               secure=False)

@app.get("/health")
def health():
    return "OK"

@app.post("/echo")
def echo():
    return jsonify(request.get_json(force=True, silent=True) or {})

@app.post("/event")
def event():
    # MinIO webhook sends S3-style Records[]
    evt = request.get_json(force=True, silent=True) or {}
    try:
        rec = evt["Records"][0]
        bucket = rec["s3"]["bucket"]["name"]
        obj = rec["s3"]["object"]["key"]
        r = client.get_object(bucket, obj)
        data = r.read(); r.close(); r.release_conn()
        return jsonify({
            "source":"object-event",
            "bucket": bucket,
            "object": obj,
            "bytes": len(data),
            "md5": hashlib.md5(data).hexdigest()
        })
    except Exception as e:
        return ("error: " + str(e), 500)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)

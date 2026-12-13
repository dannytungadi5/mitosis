import json, sys, urllib.request
disk, cmdfile = sys.argv[1], sys.argv[2]
cmd = open(cmdfile).read()
body = json.dumps({"command": cmd}).encode()
req = urllib.request.Request(
    "https://control.green.us-east-1.aws.prod.archil.com/api/disks/%s/exec" % disk,
    data=body, headers={"Authorization": "Bearer " + os.environ["ARCHIL_API_KEY"],
                        "Content-Type": "application/json"}, method="POST")
with urllib.request.urlopen(req, timeout=300) as r:
    d = json.load(r)
x = d.get("data", {})
print("disk", disk, "exit", x.get("exitCode"), x.get("timing"))
if x.get("stderr"): print("STDERR:", x["stderr"][:2000])
print(x.get("stdout", ""))

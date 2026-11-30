## flask app for hello world


from flask import Flask

app = Flask(__name__)


@app.route("/", methods={"GET"})
def home():
    return "Hello World"


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)

# http://localhost:5000/ <- from WSL
# http://127.0.0.1:5000/ <- from WSL
# http://192.168.4.66:5000/ <- from iPhone

# By default WSL2 runs behind a virtual NAT. ip addr inside WSL shows the VM's own internal address on eth0 (often 172.x.x.x), not your Windows host's LAN IP.
# $ ip addr

# To get the Windows host's IP as WSL sees it, run ip route show default | awk '{print $3}'.
# $ ip route show default | awk '{print $3}'
# eth2
# 192.168.4.1

# run ip a in WSL and ipconfig in Windows. If the IPs match, mirrored mode is active.

# Since mirrored mode is on, WSL and Windows share localhost. For your Docker tests, a port a container publishes in WSL can be opened from Windows at localhost:<port>, and other machines on your LAN can reach it at 192.168.4.66:<port> unless the Windows firewall blocks it.

# From WSL you can also run the real Windows tool: ipconfig.exe.
# $ ikpconfig.exe
# Wireless LAN adapter Wi-Fi:

#    Connection-specific DNS Suffix  . :
#    IPv4 Address. . . . . . . . . . . : 192.168.4.66
#    Subnet Mask . . . . . . . . . . . : 255.255.252.0
#    Default Gateway . . . . . . . . . : 192.168.4.1

# My local address is the IPv4 Address: 192.168.4.66

# $ uv run python ./src/docker_tests/app.py
# $ docker build -t welcome-app .
# $ docker run -p 5000:5000 welcome-app
# $ docker images
# $ docker ps
# $ docker image rm -f welcome-app
# $ docker build -t ptobarra/welcome-app .
# $ docker tag ptobarra/welcome-app ptobarra/welcome-app1

# docker ps showed nothing because it only lists running containers. docker ps -a lists all of them, and it shows stopped containers for each of your "U" images.

# Docker won't let you docker rmi an in-use image until you remove the container. The only other way is to force it with docker rmi -f, which leaves the container behind without its image.

# Remove one container: `docker rm tender_golick`
# Remove all stopped containers: `docker container prune`
# After that, unused images can be removed with `docker rmi <image>`, or all at once with d`ocker image prune -a`.

# To stop this piling up: start test containers with `--rm` so Docker deletes them when they exit:
# docker run --rm -p 5000:5000 welcome-app

# `docker image prune` only removes dangling images: images with no tag that no container uses. All nine in your list are tagged, so they all stay.

# `docker images` hides the dangling ones by default. `docker images -f dangling=true` shows four.

# `docker image prune` will delete all four

# Be careful with docker image prune -a. The -a flag removes every image not used by a container. With zero containers, that's all nine of your tagged images. Only use it if everything you care about is pushed to Docker Hub or easy to rebuild.

# ---

# docker push ptobarra/welcome-app:latest

# docker pull ptobarra/welcome-app:latest

# docker run -d -p 5000:5000 ptobarra/welcome-app:latest

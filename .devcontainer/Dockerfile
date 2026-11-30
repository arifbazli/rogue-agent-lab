FROM mcr.microsoft.com/devcontainers/python:1-3.12-bookworm

# The base image ships a Yarn apt source whose signing key is missing, which
# breaks apt-get update (and the sshd feature). Yarn is not used here.
RUN rm -f /etc/apt/sources.list.d/yarn.list

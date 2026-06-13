"""Tests for docker-compose parser."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import pytest
from parser import parse_compose, Port, ComposeFile


class TestPort:
    def test_port_str(self):
        p = Port(host="8080", container="80")
        assert str(p) == "8080:80"

    def test_port_with_protocol(self):
        p = Port(host="53", container="53", protocol="udp")
        assert str(p) == "53:53/udp"


class TestParseCompose:
    def test_empty_content(self):
        result = parse_compose("")
        assert result.service_count == 0

    def test_simple_service(self):
        content = """
services:
  web:
    image: nginx:latest
    ports:
      - "8080:80"
"""
        result = parse_compose(content)
        assert result.service_count == 1
        assert result.services[0].name == "web"
        assert result.services[0].image == "nginx:latest"
        assert len(result.services[0].ports) == 1

    def test_multiple_services(self):
        content = """
services:
  web:
    image: nginx
  api:
    image: node:18
    depends_on:
      - db
  db:
    image: postgres:15
"""
        result = parse_compose(content)
        assert result.service_count == 3
        names = [s.name for s in result.services]
        assert "web" in names
        assert "api" in names
        assert "db" in names

    def test_environment_dict(self):
        content = """
services:
  db:
    image: postgres
    environment:
      POSTGRES_DB: myapp
      POSTGRES_PASSWORD: secret
"""
        result = parse_compose(content)
        assert result.services[0].environment["POSTGRES_DB"] == "myapp"
        assert result.services[0].environment["POSTGRES_PASSWORD"] == "secret"

    def test_environment_list(self):
        content = """
services:
  app:
    image: node
    environment:
      - NODE_ENV=production
      - PORT=3000
"""
        result = parse_compose(content)
        assert result.services[0].environment["NODE_ENV"] == "production"
        assert result.services[0].environment["PORT"] == "3000"

    def test_volumes(self):
        content = """
services:
  db:
    image: postgres
    volumes:
      - ./data:/var/lib/postgresql/data
"""
        result = parse_compose(content)
        assert len(result.services[0].volumes) == 1

    def test_depends_on_dict(self):
        content = """
services:
  web:
    image: nginx
    depends_on:
      api:
        condition: service_healthy
  api:
    image: node
"""
        result = parse_compose(content)
        assert "api" in result.services[0].depends_on

    def test_named_volumes(self):
        content = """
services:
  db:
    image: postgres
    volumes:
      - db-data:/var/lib/postgresql/data

volumes:
  db-data:
"""
        result = parse_compose(content)
        assert "db-data" in result.volumes

    def test_custom_networks(self):
        content = """
services:
  web:
    image: nginx
    networks:
      - frontend

networks:
  frontend:
    driver: bridge
"""
        result = parse_compose(content)
        assert "frontend" in result.networks
        assert "frontend" in result.services[0].networks

    def test_healthcheck(self):
        content = """
services:
  web:
    image: nginx
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost"]
      interval: 30s
      timeout: 10s
      retries: 3
"""
        result = parse_compose(content)
        assert result.services[0].healthcheck["interval"] == "30s"

    def test_to_prompt(self):
        content = """
services:
  web:
    image: nginx
    ports:
      - "8080:80"
"""
        result = parse_compose(content)
        prompt = result.to_prompt()
        assert "Service: web" in prompt
        assert "nginx" in prompt
        assert "8080:80" in prompt

    def test_restart_policy(self):
        content = """
services:
  api:
    image: node
    restart: unless-stopped
"""
        result = parse_compose(content)
        assert result.services[0].restart == "unless-stopped"

    def test_build_context(self):
        content = """
services:
  app:
    build: .
    image: myapp
"""
        result = parse_compose(content)
        assert result.services[0].build == "."

    def test_command(self):
        content = """
services:
  worker:
    image: python
    command: python worker.py
"""
        result = parse_compose(content)
        assert "worker.py" in result.services[0].command


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

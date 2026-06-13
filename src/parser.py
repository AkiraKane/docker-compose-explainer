"""Parse docker-compose.yml into structured data."""

import json
from dataclasses import dataclass, field


@dataclass
class Port:
    """A port mapping."""
    host: str
    container: str
    protocol: str = "tcp"

    def __str__(self):
        proto = f"/{self.protocol}" if self.protocol != "tcp" else ""
        return f"{self.host}:{self.container}{proto}"


@dataclass
class Service:
    """A single service in docker-compose."""
    name: str
    image: str = ""
    build: str = ""
    ports: list[Port] = field(default_factory=list)
    volumes: list[str] = field(default_factory=list)
    environment: dict[str, str] = field(default_factory=dict)
    depends_on: list[str] = field(default_factory=list)
    command: str = ""
    restart: str = ""
    networks: list[str] = field(default_factory=list)
    healthcheck: dict = field(default_factory=dict)
    labels: dict[str, str] = field(default_factory=dict)


@dataclass
class ComposeFile:
    """Parsed docker-compose.yml."""
    version: str = ""
    services: list[Service] = field(default_factory=list)
    volumes: dict[str, dict] = field(default_factory=dict)
    networks: dict[str, dict] = field(default_factory=dict)

    @property
    def service_count(self) -> int:
        return len(self.services)

    def to_prompt(self) -> str:
        """Convert to prompt-friendly string for LLM."""
        parts = []
        if self.version:
            parts.append(f"Compose version: {self.version}")
        parts.append(f"Services: {self.service_count}")
        parts.append("")

        for svc in self.services:
            parts.append(f"Service: {svc.name}")
            if svc.image:
                parts.append(f"  Image: {svc.image}")
            if svc.build:
                parts.append(f"  Build: {svc.build}")
            if svc.ports:
                parts.append(f"  Ports: {', '.join(str(p) for p in svc.ports)}")
            if svc.volumes:
                parts.append(f"  Volumes: {', '.join(svc.volumes)}")
            if svc.environment:
                env_str = ", ".join(f"{k}={v}" for k, v in svc.environment.items())
                parts.append(f"  Environment: {env_str}")
            if svc.depends_on:
                parts.append(f"  Depends on: {', '.join(svc.depends_on)}")
            if svc.command:
                parts.append(f"  Command: {svc.command}")
            if svc.restart:
                parts.append(f"  Restart: {svc.restart}")
            if svc.networks:
                parts.append(f"  Networks: {', '.join(svc.networks)}")
            if svc.healthcheck:
                parts.append(f"  Healthcheck: {json.dumps(svc.healthcheck)}")
            parts.append("")

        if self.volumes:
            parts.append(f"Named volumes: {', '.join(self.volumes.keys())}")
        if self.networks:
            parts.append(f"Custom networks: {', '.join(self.networks.keys())}")

        return "\n".join(parts)


def _parse_ports(ports_raw) -> list[Port]:
    """Parse port mappings."""
    result = []
    if not ports_raw:
        return result

    for p in ports_raw:
        p_str = str(p)
        # Handle "host:container", "host:container/protocol", "container"
        parts = p_str.split(":")
        protocol = "tcp"
        if "/" in parts[-1]:
            parts[-1], protocol = parts[-1].split("/")

        if len(parts) == 2:
            result.append(Port(host=parts[0], container=parts[1], protocol=protocol))
        elif len(parts) == 1:
            result.append(Port(host=parts[0], container=parts[0], protocol=protocol))
        elif len(parts) == 3:
            result.append(Port(host=parts[0], container=parts[2], protocol=protocol))

    return result


def _parse_environment(env_raw) -> dict[str, str]:
    """Parse environment variables."""
    if not env_raw:
        return {}

    result = {}
    if isinstance(env_raw, dict):
        result = {str(k): str(v) for k, v in env_raw.items()}
    elif isinstance(env_raw, list):
        for item in env_raw:
            item_str = str(item)
            if "=" in item_str:
                key, value = item_str.split("=", 1)
                result[key] = value
            else:
                result[item_str] = ""

    return result


def parse_compose(content: str) -> ComposeFile:
    """Parse docker-compose.yml content."""
    # Try to use PyYAML if available, otherwise use simple parsing
    try:
        import yaml
        data = yaml.safe_load(content)
    except ImportError:
        data = _simple_yaml_parse(content)

    if not data or not isinstance(data, dict):
        return ComposeFile()

    compose = ComposeFile(version=str(data.get("version", "")))

    # Parse services
    services_raw = data.get("services", {})
    if isinstance(services_raw, dict):
        for name, config in services_raw.items():
            if not isinstance(config, dict):
                continue

            service = Service(name=name)
            service.image = config.get("image", "")
            service.build = str(config.get("build", ""))
            service.ports = _parse_ports(config.get("ports"))
            service.volumes = [str(v) for v in config.get("volumes", [])]
            service.environment = _parse_environment(config.get("environment"))
            service.command = str(config.get("command", ""))
            service.restart = config.get("restart", "")

            # depends_on can be list or dict
            deps = config.get("depends_on", [])
            if isinstance(deps, dict):
                service.depends_on = list(deps.keys())
            elif isinstance(deps, list):
                service.depends_on = [str(d) for d in deps]

            # networks
            nets = config.get("networks", [])
            if isinstance(nets, list):
                service.networks = [str(n) for n in nets]
            elif isinstance(nets, dict):
                service.networks = list(nets.keys())

            # healthcheck
            hc = config.get("healthcheck", {})
            if isinstance(hc, dict):
                service.healthcheck = hc

            compose.services.append(service)

    # Parse volumes
    volumes_raw = data.get("volumes", {})
    if isinstance(volumes_raw, dict):
        compose.volumes = volumes_raw

    # Parse networks
    networks_raw = data.get("networks", {})
    if isinstance(networks_raw, dict):
        compose.networks = networks_raw

    return compose


def _simple_yaml_parse(content: str) -> dict:
    """Simple YAML parser for basic docker-compose files (no PyYAML dependency)."""
    import re
    result = {}
    current_section = None
    current_service = None
    indent_stack = []

    for line in content.split("\n"):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue

        # Calculate indent
        indent = len(line) - len(line.lstrip())

        # Top-level keys
        if indent == 0 and ":" in stripped:
            key = stripped.split(":")[0].strip()
            if key in ("version", "services", "volumes", "networks"):
                current_section = key
                result[key] = {} if key != "version" else stripped.split(":")[1].strip().strip("'\"")
                current_service = None
            continue

        if current_section == "services" and indent == 2 and ":" in stripped:
            current_service = stripped.split(":")[0].strip()
            result.setdefault("services", {})[current_service] = {}
            continue

        if current_service and indent >= 4 and ":" in stripped:
            key, _, value = stripped.partition(":")
            key = key.strip().lstrip("- ")
            value = value.strip()
            if value:
                result["services"][current_service][key] = value

    return result


def parse_compose_file(filepath: str) -> ComposeFile:
    """Parse a docker-compose.yml file."""
    with open(filepath) as f:
        content = f.read()
    return parse_compose(content)

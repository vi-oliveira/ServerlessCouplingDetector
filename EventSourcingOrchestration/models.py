from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Set

try:
    from .constants import CODE_EXTENSIONS, CONFIG_IAC_EXTENSIONS
except ImportError:
    from constants import CODE_EXTENSIONS, CONFIG_IAC_EXTENSIONS

# =============================================================================
# DATA STRUCTURES
# =============================================================================


@dataclass
class RepoFile:
    path: str
    sha: str
    size: int
    content: str = ""

    @property
    def extension(self) -> str:
        return Path(self.path).suffix.lower()

    @property
    def language(self) -> Optional[str]:
        return CODE_EXTENSIONS.get(self.extension)

    @property
    def is_code(self) -> bool:
        return self.extension in CODE_EXTENSIONS

    @property
    def is_config_or_iac(self) -> bool:
        return self.extension in CONFIG_IAC_EXTENSIONS or Path(self.path).name.lower() in {
            "dockerfile",
            "samconfig.toml",
            "wrangler.toml",
        }


@dataclass
class FunctionUnit:
    file_path: str
    language: str
    name: str
    kind: str  # function, method, lambda, orchestration_definition, iac_construct
    start_line: int
    end_line: int
    params: str
    decorators: List[str]
    body: str
    enclosing_class: Optional[str] = None
    roles: Set[str] = field(default_factory=set)
    matched_lines: Dict[str, Set[int]] = field(
        default_factory=lambda: {"Origin": set(), "Destination": set(), "Orchestrator": set()}
    )
    matched_keywords: Dict[str, Dict[int, Set[str]]] = field(
        default_factory=lambda: {"Origin": {}, "Destination": {}, "Orchestrator": {}}
    )
    outbound_channels: Set[str] = field(default_factory=set)
    inbound_channels: Set[str] = field(default_factory=set)
    invoked_targets: Set[str] = field(default_factory=set)
    orchestrated_targets: Set[str] = field(default_factory=set)
    has_provider_evidence: bool = False
    has_strong_coupling_api: bool = False
    has_verified_stream_origin: bool = False
    is_isolated: bool = False


@dataclass
class IaCBinding:
    file_path: str
    line: int
    binding_type: str  # trigger, orchestration, resource
    channel_name: str
    target_handler: str
    raw_snippet: str


@dataclass
class CouplingFinding:
    file_path: str
    line: int
    roles: List[str]
    keywords: List[str]



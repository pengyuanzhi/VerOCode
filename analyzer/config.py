"""
Configuration management for VerOCode Analyzer
"""

import os
from pathlib import Path
from typing import Optional, List

from pydantic import BaseModel, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class AnalysisConfig(BaseModel):
    """Configuration for coverage analysis"""

    source_dirs: List[str] = Field(default_factory=lambda: ["./src"])
    exclude_patterns: List[str] = Field(
        default_factory=lambda: ["*/test/*", "*/third_party/*", "*/generated/*"]
    )
    enable_branch_coverage: bool = True
    enable_function_coverage: bool = True
    enable_condition_coverage: bool = True
    enable_mcdc: bool = False


class OutputConfig(BaseModel):
    """Configuration for output generation"""

    format: str = "xml"
    directory: str = "./coverage_output"
    include_source: bool = True
    include_annotations: bool = True
    pretty_print: bool = True


class ThresholdConfig(BaseModel):
    """Coverage threshold configuration"""

    project_minimum: float = 80.0
    module_minimum: float = 75.0
    file_minimum: float = 70.0
    function_minimum: float = 60.0
    block_on_failure: bool = False


class VerOCodeConfig(BaseSettings):
    """Main configuration for VerOCode Analyzer"""

    model_config = SettingsConfigDict(
        env_prefix="VEROCODE_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    analysis: AnalysisConfig = Field(default_factory=AnalysisConfig)
    output: OutputConfig = Field(default_factory=OutputConfig)
    thresholds: ThresholdConfig = Field(default_factory=ThresholdConfig)

    # Additional settings
    verbose: int = 0
    quiet: bool = False
    debug_info_path: Optional[str] = None

    @classmethod
    def from_yaml(cls, path: str) -> "VerOCodeConfig":
        """Load configuration from YAML file"""
        try:
            import yaml
        except ImportError:
            raise ImportError("PyYAML is required to load YAML config files")

        config_file = Path(path)
        if not config_file.exists():
            raise FileNotFoundError(f"Configuration file not found: {path}")

        with open(config_file, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)

        return cls(**data)

    @classmethod
    def from_json(cls, path: str) -> "VerOCodeConfig":
        """Load configuration from JSON file"""
        import json

        config_file = Path(path)
        if not config_file.exists():
            raise FileNotFoundError(f"Configuration file not found: {path}")

        with open(config_file, "r", encoding="utf-8") as f:
            data = json.load(f)

        return cls(**data)

    @field_validator("analysis", "output", "thresholds", mode="before")
    @classmethod
    def validate_nested_configs(cls, v):
        """Validate nested configuration objects"""
        if isinstance(v, dict):
            return v
        return v

"""Versioned, validated JSON backups of one active workspace."""
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

import database as db

MAX_BACKUP_BYTES = 20 * 1024 * 1024


class BackupModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class BackupProfile(BackupModel):
    name: str = Field(min_length=1, max_length=80)
    role: str | None = Field(default=None, max_length=120)


class BackupTask(BackupModel):
    title: str = Field(min_length=1, max_length=2000)
    owner: str | None = Field(default=None, max_length=500)
    due_date: date | None = None
    priority: Literal["low", "medium", "high"]
    completed: bool = False


class BackupNote(BackupModel):
    body: str = Field(min_length=1, max_length=100000)
    summary: str = Field(min_length=1, max_length=100000)
    project: str | None = Field(default=None, max_length=2000)
    source_name: str | None = Field(default=None, max_length=500)
    created_at: str = Field(max_length=40)
    tasks: list[BackupTask] = Field(max_length=10000)

    @field_validator("created_at")
    @classmethod
    def valid_timestamp(cls, value):
        datetime.fromisoformat(value)
        return value


class WorkspaceBackup(BackupModel):
    format: Literal["ai-organiser-workspace"]
    version: Literal[1]
    profile: BackupProfile
    notes: list[BackupNote] = Field(max_length=10000)


def export_backup(profile_id):
    backup = WorkspaceBackup.model_validate(db.export_workspace(profile_id))
    data = backup.model_dump_json(indent=2).encode("utf-8")
    if len(data) > MAX_BACKUP_BYTES:
        raise ValueError("This workspace exceeds the 20 MB backup limit.")
    return data


def parse_backup(data):
    if len(data) > MAX_BACKUP_BYTES:
        raise ValueError("Backup files must be 20 MB or smaller.")
    try:
        return WorkspaceBackup.model_validate_json(data)
    except ValidationError as exc:
        raise ValueError("This file is not a supported AI Organiser workspace backup.") from exc


def restore_backup(data, name):
    backup = parse_backup(data)
    return db.import_workspace(name, backup.model_dump(mode="json"))

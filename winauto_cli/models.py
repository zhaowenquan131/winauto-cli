from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class Selector:
    title: str | None = None
    title_re: str | None = None
    name: str | None = None
    auto_id: str | None = None
    control_type: str | None = None
    class_name: str | None = None
    index: int | None = None

    def to_kwargs(self) -> dict[str, object]:
        kwargs: dict[str, object] = {}
        if self.title:
            kwargs["title"] = self.title
        if self.title_re:
            kwargs["title_re"] = self.title_re
        if self.name:
            kwargs["title"] = self.name
        if self.auto_id:
            kwargs["auto_id"] = self.auto_id
        if self.control_type:
            kwargs["control_type"] = self.control_type
        if self.class_name:
            kwargs["class_name"] = self.class_name
        if self.index is not None:
            kwargs["found_index"] = self.index
        return kwargs

    def is_empty(self) -> bool:
        return not any(
            [
                self.title,
                self.title_re,
                self.name,
                self.auto_id,
                self.control_type,
                self.class_name,
                self.index is not None,
            ]
        )


@dataclass(slots=True)
class RuntimeOptions:
    backend: str = "uia"
    timeout: float = 5.0
    top_level_only: bool = False
    verbose: bool = False

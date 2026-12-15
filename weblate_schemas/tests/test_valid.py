# Copyright © Michal Čihař <michal@weblate.org>
#
# SPDX-License-Identifier: MIT

"""Test schemas are valid."""

import copy
from typing import Any, TypeAlias

import pytest
from jsonschema import Draft202012Validator, validate
from jsonschema.exceptions import ValidationError

from weblate_schemas import load_schema, validate_schema

JSONData: TypeAlias = dict[str, Any]


def test_kotlin_sdk_build() -> None:
    """Validate build metadata and reject malformed resource mappings."""
    data = {
        "packageName": "org.weblate.sample",
        "versionCode": 1,
        "strings": {"hello": "0x7f090003"},
        "plurals": {"count": "0x7f080004"},
    }
    validate_schema(data, "weblate-kotlin-sdk-build.schema.json")
    validate_schema(
        {
            "packageName": data["packageName"],
            "versionCode": 1,
            "plurals": data["plurals"],
        },
        "weblate-kotlin-sdk-build.schema.json",
    )
    for change in (
        {"schemaVersion": 2},
        {"packageName": "org.weblate.sample\n"},
        {"versionCode": 0},
        {"strings": {}, "plurals": {}},
        {"strings": {"../bad": "0x7f090003"}},
        {"strings": {"hello": "0x7f000003"}},
        {"strings": {"hello": "0x7f090003\n"}},
        {"unknown": True},
    ):
        with pytest.raises(ValidationError):
            validate_schema(data | change, "weblate-kotlin-sdk-build.schema.json")


def test_kotlin_sdk_manifest() -> None:
    """Validate published manifest structure and artifact descriptors."""
    digest = "a" * 64
    data = {
        "schemaVersion": 1,
        "packageName": "org.weblate.sample",
        "versionCode": 1,
        "locales": {
            "fr": {
                "url": f"../../artifacts/{digest}.arsc",
                "sha256": digest,
                "size": 123,
            }
        },
    }
    validate_schema(data, "weblate-kotlin-sdk-manifest.schema.json")
    validate_schema(data | {"locales": {}}, "weblate-kotlin-sdk-manifest.schema.json")
    for change in (
        {"schemaVersion": 2},
        {"packageName": "org.weblate.sample\n"},
        {"locales": {"fr": data["locales"]["fr"] | {"size": 0}}},
        {"locales": {"fr": data["locales"]["fr"] | {"sha256": "bad"}}},
        {"locales": {"fr": data["locales"]["fr"] | {"sha256": digest + "\n"}}},
        {"locales": {"fr": data["locales"]["fr"] | {"url": "/bad"}}},
        {
            "locales": {
                "fr": data["locales"]["fr"]
                | {"url": data["locales"]["fr"]["url"] + "\n"}
            }
        },
        {"unknown": True},
    ):
        with pytest.raises(ValidationError):
            validate_schema(data | change, "weblate-kotlin-sdk-manifest.schema.json")


def test_validate_manual() -> None:
    """Test manual memory schema validation using jsonschema.validate directly."""
    validate([], load_schema("weblate-memory.schema.json"))


def test_memory() -> None:
    """Test validate schema API."""
    validate_schema([], "weblate-memory.schema.json")


def test_memory_newline() -> None:
    """Test memory entry containing newlines."""
    validate_schema(
        [
            {
                "source": "Error reading config file {filename!r}:\n{error_msg}",
                "context": "Error message shown when reading config file fails",
                "target": "Fehler der Konfigurationsdatei {filename!r}:\n{error_msg}",
                "source_language": "en",
                "target_language": "de",
                "origin": "myproject/mycomponent",
                "category": 10000004,
                "status": 1,
            }
        ],
        "weblate-memory.schema.json",
    )


def test_memory_without_optional() -> None:
    """Test memory entry without optional fields."""
    validate_schema(
        [
            {
                "source": "Error reading config file {filename!r}:\n{error_msg}",
                "target": "Fehler der Konfigurationsdatei {filename!r}:\n{error_msg}",
                "source_language": "en",
                "target_language": "de",
                "origin": "myproject/mycomponent",
                "category": 10000004,
            }
        ],
        "weblate-memory.schema.json",
    )


def _assert_saved_search_limit(data: JSONData, schema: str) -> None:
    validate_schema(data, schema)
    searches = [
        {"name": f"Search {index}", "query": "has:comment", "description": ""}
        for index in range(51)
    ]
    for count in (0, 50):
        validate_schema({**data, "saved_searches": searches[:count]}, schema)
    with pytest.raises(ValidationError) as error:
        validate_schema({**data, "saved_searches": searches}, schema)
    assert error.value.validator == "maxItems"
    assert list(error.value.path) == ["saved_searches"]


def test_userdata_saved_search_limit() -> None:
    """Validate user data and enforce its saved search limit."""
    _assert_saved_search_limit(
        {
            "basic": {
                "username": "nijel",
                "full_name": "Weblate Admin",
                "email": "michal@cihar.com",
                "date_joined": "2019-11-18T18:53:54.862Z",
            },
            "profile": {
                "language": "cs",
                "suggested": 1,
                "translated": 24,
                "uploaded": 1,
                "hide_completed": False,
                "secondary_in_zen": True,
                "hide_source_secondary": False,
                "listing_columns": ["total", "untranslated", "checks"],
                "editor_link": "",
                "translate_mode": 0,
                "zen_mode": 0,
                "special_chars": "\u00a0 ",
                "dashboard_view": 1,
                "dashboard_component_list": None,
                "languages": ["cs", "vi"],
                "secondary_languages": ["sk"],
                "watched": ["weblate"],
            },
            "notifications": [
                {
                    "notification": "new-string",
                    "scope": 30,
                    "frequency": 1,
                    "project": "weblate",
                    "component": None,
                    "onetime": True,
                },
                {
                    "notification": "new-string",
                    "scope": 40,
                    "frequency": 1,
                    "project": None,
                    "component": "weblate/application",
                    "onetime": False,
                },
            ],
            "auditlog": [
                {
                    "address": "127.0.0.1",
                    "user_agent": "PC / Linux / Firefox 70.0",
                    "timestamp": "2019-11-18T18:58:30.845Z",
                    "activity": "login",
                },
            ],
        },
        "weblate-userdata.schema.json",
    )


@pytest.fixture(name="base_backup")
def fixture_base_backup() -> JSONData:
    """Provide a complete valid project backup."""
    return {
        "metadata": {
            "version": "4.13",
            "server": "Weblate",
            "domain": "weblate.example.com",
            "timestamp": "2021-11-18T18:53:54.862Z",
        },
        "project": {
            "name": "Hello",
            "slug": "hello",
            "web": "https://weblate.org/",
            "instructions": "",
            "use_shared_tm": False,
            "contribute_shared_tm": False,
            "use_workspace_tm": True,
            "contribute_workspace_tm": True,
            "autoclean_tm": True,
            "access_control": 0,
            "public_sharing": False,
            "enforced_2fa": True,
            "translation_review": False,
            "source_review": False,
            "commit_policy": 20,
            "enable_hooks": False,
            "language_aliases": "",
        },
        "labels": [],
        "categories": [
            {
                "name": "My category",
                "slug": "my-category",
                "check_flags": "xml-text",
                "enforced_checks": ["same"],
                "license": "MIT",
                "agreement": "Category agreement",
                "new_lang": "add",
                "language_code_style": "posix",
                "secondary_language": None,
                "commit_message": "Category commit message",
                "add_message": "Category add message",
                "delete_message": "Category delete message",
                "merge_message": "Category merge message",
                "addon_message": "Category add-on message",
                "pull_message": "Category pull message",
                "inherit_license": True,
                "inherit_agreement": True,
                "inherit_new_lang": True,
                "inherit_language_code_style": True,
                "inherit_secondary_language": True,
                "inherit_enforced_checks": True,
                "inherit_commit_message": True,
                "inherit_add_message": True,
                "inherit_delete_message": True,
                "inherit_merge_message": True,
                "inherit_addon_message": True,
                "inherit_pull_message": True,
                "categories": [
                    {
                        "name": "My Subcategory",
                        "slug": "my-subcategory",
                        "secondary_language": "de",
                        "enforced_checks": ["duplicate"],
                        "inherit_enforced_checks": False,
                        "categories": [],
                    }
                ],
            }
        ],
    }


@pytest.mark.parametrize(
    ("section", "field", "value"),
    [
        ("metadata", "timestamp", "2026-02-30T12:00:00Z"),
        ("metadata", "domain", "invalid host"),
        ("project", "web", "https://example.com/invalid path"),
    ],
)
def test_backup_rejects_invalid_formats(
    base_backup: JSONData, section: str, field: str, value: str
) -> None:
    """Continue enforcing formats with the current schema dialect."""
    base_backup[section][field] = value
    with pytest.raises(ValidationError):
        validate_schema(base_backup, "weblate-backup.schema.json")


@pytest.mark.parametrize(
    ("component", "exclude"),
    [("my-category/test-component", "^release/"), (None, "")],
)
def test_backup_branch_discovery(
    base_backup: JSONData, component: str | None, exclude: str
) -> None:
    """Accept project branch discovery settings."""
    base_backup["project"]["branch_discovery_component"] = component
    base_backup["project"]["branch_discovery_exclude"] = exclude
    validate_schema(base_backup, "weblate-backup.schema.json")


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("branch_discovery_component", ""),
        ("branch_discovery_component", 42),
        ("branch_discovery_exclude", None),
        ("branch_discovery_exclude", "x" * 201),
    ],
)
def test_backup_rejects_invalid_branch_discovery(
    base_backup: JSONData, field: str, value: object
) -> None:
    """Reject malformed project branch discovery settings."""
    base_backup["project"][field] = value
    with pytest.raises(ValidationError):
        validate_schema(base_backup, "weblate-backup.schema.json")


def test_backup_saved_search_limit(base_backup: JSONData) -> None:
    """Enforce the project backup saved search limit."""
    _assert_saved_search_limit(base_backup, "weblate-backup.schema.json")


def test_backup(base_backup: JSONData) -> None:
    """Test backup schema being valid."""
    backup_without_teams = base_backup.copy()

    validate_schema(
        backup_without_teams,
        "weblate-backup.schema.json",
    )

    backup_with_teams = base_backup.copy()
    backup_with_teams["teams"] = [
        {
            "name": "English Translation Team",
            "roles": ["Translate"],
            "components": ["my-category/test-component", "glossary"],
            "language_selection": 0,
            "languages": ["en", "en_CA", "ang", "en_IN", "en_GB"],
            "admins": [],
            "enforced_2fa": False,
            "members": [],
            "autogroups": ["^.*$"],
        },
        {
            "name": "Administration",
            "roles": ["Administration", "Manage languages"],
            "components": [],
            "language_selection": 1,
            "languages": [],
            "admins": [],
            "enforced_2fa": True,
            "members": [
                "admin",
                {"username": "reviewer-cs", "limit_languages": ["cs"]},
            ],
            "autogroups": ["^$"],
        },
    ]
    validate_schema(
        backup_with_teams,
        "weblate-backup.schema.json",
    )

    saved_search = {
        "name": "Important",
        "query": "priority:>100",
        "description": "Translate first",
    }
    backup_with_saved_searches = copy.deepcopy(base_backup)
    backup_with_saved_searches["saved_searches"] = [
        saved_search,
        {"name": "Comments", "query": "has:comment", "description": ""},
    ]
    validate_schema(backup_with_saved_searches, "weblate-backup.schema.json")
    for saved_searches in (
        saved_search,
        [{"name": "Important", "query": "priority:>100"}],
        [saved_search | {"unknown": True}],
        [saved_search | {"query": None}],
        [saved_search | {"name": "x" * 191}],
        [saved_search | {"description": "x" * 251}],
    ):
        invalid_saved_searches = copy.deepcopy(base_backup)
        invalid_saved_searches["saved_searches"] = saved_searches
        with pytest.raises(ValidationError):
            validate_schema(invalid_saved_searches, "weblate-backup.schema.json")

    for internal in (False, True):
        typed_backup = copy.deepcopy(backup_with_teams)
        typed_backup["teams"][0]["internal"] = internal
        validate_schema(typed_backup, "weblate-backup.schema.json")

    for internal in ("true", 0, None, []):
        invalid_backup = copy.deepcopy(backup_with_teams)
        invalid_backup["teams"][0]["internal"] = internal
        with pytest.raises(ValidationError):
            validate_schema(invalid_backup, "weblate-backup.schema.json")

    backup_with_inherited_settings: JSONData = {
        **base_backup,
        "project": {
            **base_backup["project"],
            "check_flags": "safe-html, strict-same",
            "enforced_checks": ["same", "duplicate"],
            "license": "MIT",
            "agreement": "Contributor agreement",
            "new_lang": "add",
            "language_code_style": "posix",
            "secondary_language": "de",
            "commit_message": "Commit message",
            "add_message": "Add message",
            "delete_message": "Delete message",
            "merge_message": "Merge message",
            "addon_message": "Add-on message",
            "pull_message": "Pull message",
            "inherit_license": True,
            "inherit_agreement": True,
            "inherit_new_lang": True,
            "inherit_language_code_style": True,
            "inherit_secondary_language": True,
            "inherit_enforced_checks": True,
            "inherit_commit_message": True,
            "inherit_add_message": True,
            "inherit_delete_message": True,
            "inherit_merge_message": True,
            "inherit_addon_message": True,
            "inherit_pull_message": True,
        },
    }
    validate_schema(
        backup_with_inherited_settings,
        "weblate-backup.schema.json",
    )
    invalid_enforced_checks = copy.deepcopy(backup_with_inherited_settings)
    invalid_enforced_checks["project"]["enforced_checks"] = [1]
    with pytest.raises(ValidationError):
        validate_schema(
            invalid_enforced_checks,
            "weblate-backup.schema.json",
        )
    invalid_inheritance = copy.deepcopy(base_backup)
    invalid_inheritance["categories"][0]["inherit_enforced_checks"] = "yes"
    with pytest.raises(ValidationError):
        validate_schema(
            invalid_inheritance,
            "weblate-backup.schema.json",
        )
    invalid_commit_policy = copy.deepcopy(base_backup)
    invalid_commit_policy["project"]["commit_policy"] = 10
    with pytest.raises(ValidationError):
        validate_schema(
            invalid_commit_policy,
            "weblate-backup.schema.json",
        )
    invalid_autoclean_tm = copy.deepcopy(base_backup)
    invalid_autoclean_tm["project"]["autoclean_tm"] = "yes"
    with pytest.raises(ValidationError):
        validate_schema(
            invalid_autoclean_tm,
            "weblate-backup.schema.json",
        )

    backup_with_set_language_team = base_backup.copy()
    backup_with_set_language_team["project"]["set_language_team"] = True
    validate_schema(
        backup_with_set_language_team,
        "weblate-backup.schema.json",
    )


def test_backup_nested_categories(base_backup: JSONData) -> None:
    """Validate every nested category, including later siblings and deeper children."""
    backup_with_nested_categories = copy.deepcopy(base_backup)
    child = {"name": "Child", "slug": "my-category/child", "categories": []}
    backup_with_nested_categories["categories"][0]["categories"] = [
        child,
        {
            "name": "Sibling",
            "slug": "my-category/sibling",
            "categories": [
                {
                    "name": "First leaf",
                    "slug": "my-category/sibling/first",
                    "categories": [],
                },
                {
                    "name": "Second leaf",
                    "slug": "my-category/sibling/second",
                    "categories": [],
                },
            ],
        },
    ]
    validate_schema(backup_with_nested_categories, "weblate-backup.schema.json")
    backup_with_empty_categories = copy.deepcopy(base_backup)
    backup_with_empty_categories["categories"][0]["categories"] = []
    validate_schema(backup_with_empty_categories, "weblate-backup.schema.json")

    for nested in (False, True):
        for invalid_child in (
            "invalid",
            {key: value for key, value in child.items() if key != "name"},
            {key: value for key, value in child.items() if key != "slug"},
            {key: value for key, value in child.items() if key != "categories"},
        ):
            invalid_backup = copy.deepcopy(backup_with_nested_categories)
            children = invalid_backup["categories"][0]["categories"]
            if nested:
                children = children[1]["categories"]
            children[1] = invalid_child
            with pytest.raises(ValidationError):
                validate_schema(invalid_backup, "weblate-backup.schema.json")


def test_backup_blank_url() -> None:
    """Test backup schema being valid with blank url."""
    validate_schema(
        {
            "metadata": {
                "version": "4.13",
                "server": "Weblate",
                "domain": "weblate.example.com",
                "timestamp": "2021-11-18T18:53:54.862Z",
            },
            "project": {
                "name": "Hello",
                "slug": "hello",
                "web": "",
                "instructions": "",
                "set_language_team": False,
                "use_shared_tm": False,
                "contribute_shared_tm": False,
                "access_control": 0,
                "translation_review": False,
                "source_review": False,
                "enable_hooks": False,
                "language_aliases": "",
            },
            "labels": [],
        },
        "weblate-backup.schema.json",
    )


def test_backup_unicode_url() -> None:
    """Test backup schema being valid with unicode URL."""
    validate_schema(
        {
            "metadata": {
                "version": "4.13",
                "server": "Weblate",
                "domain": "weblate.example.com",
                "timestamp": "2021-11-18T18:53:54.862Z",
            },
            "project": {
                "name": "Hello",
                "slug": "hello",
                "web": "https://example.com/Tradução%20Divine%20Divinity",
                "instructions": "",
                "set_language_team": False,
                "use_shared_tm": False,
                "contribute_shared_tm": False,
                "access_control": 0,
                "translation_review": False,
                "source_review": False,
                "enable_hooks": False,
                "language_aliases": "",
            },
            "labels": [],
        },
        "weblate-backup.schema.json",
    )


@pytest.fixture
def component_backup() -> JSONData:
    """Return a component backup without optional glossary review fields."""
    return {
        "component": {
            "name": "Demo",
            "slug": "demo",
            "vcs": "git",
            "repo": "https://github.com/WeblateOrg/demo.git",
            "push": "",
            "repoweb": "",
            "report_source_bugs": "",
            "branch": "main",
            "push_branch": "",
            "filemask": "po/*.po",
            "screenshot_filemask": "screenshots/*.png",
            "template": "",
            "edit_template": False,
            "intermediate": "",
            "new_base": "",
            "file_format": "po",
            "file_format_params": {"po_line_wrap": 65535},
            "locked": False,
            "hide_glossary_matches": True,
            "allow_translation_propagation": True,
            "contribute_project_tm": False,
            "enable_suggestions": True,
            "suggestion_voting": True,
            "suggestion_autoaccept": 2,
            "check_flags": "",
            "enforced_checks": [],
            "license": "",
            "agreement": "",
            "new_lang": "contact",
            "language_code_style": "",
            "manage_units": True,
            "merge_style": "rebase",
            "commit_message": "",
            "add_message": "",
            "delete_message": "",
            "merge_message": "",
            "addon_message": "",
            "pull_message": "",
            "push_on_commit": False,
            "commit_pending_age": 24,
            "auto_lock_error": False,
            "source_language": "en",
            "language_regex": "^[^.]+$",
            "key_filter": "^keep",
            "variant_regex": "",
            "priority": 100,
            "restricted": False,
            "is_glossary": False,
            "glossary_color": "",
            "remote_revision": "",
            "local_revision": "",
        },
        "translations": [
            {
                "id": 1,
                "language_code": "cs",
                "plural": {
                    "source": 1,
                    "number": 3,
                    "formula": "(n==1) ? 0 : (n>=2 && n<=4) ? 1 : 2",
                    "type": 2,
                },
                "revision": "a" * 40,
                "filename": "po/cs.po",
            },
        ],
        "units": [
            {
                "translation_id": 10,
                "id_hash": "1234567890abcdef",
                "location": "",
                "context": "",
                "note": "",
                "flags": "",
                "source": "Source",
                "previous_source": "",
                "target": "Source",
                "state": 100,
                "original_state": 100,
                "details": {},
                "position": 1,
                "num_words": 1,
                "priority": 100,
                "pending": False,
                "timestamp": "2019-11-18T18:58:30.845Z",
                "extra_flags": "",
                "explanation": "",
                "labels": ["demo"],
                "comments": [
                    {
                        "comment": "Comment",
                        "user": "nijel",
                        "timestamp": "2019-11-18T18:58:30.845Z",
                        "resolved": False,
                    }
                ],
                "checks": [
                    {
                        "name": "end_stop",
                        "dismissed": False,
                    }
                ],
                "suggestions": [
                    {
                        "user": "nijel",
                        "target": "Sources",
                        "timestamp": "2019-11-18T18:58:30.845Z",
                        "votes": [{"user": "nijel", "value": 1}],
                    }
                ],
            }
        ],
        "screenshots": [
            {
                "name": "Test",
                "image": "test.png",
                "translation_id": 10,
                "units": ["1234567890abcdef"],
                "timestamp": "2019-11-18T18:58:30.845Z",
                "user": "nijel",
            }
        ],
    }


def test_component(component_backup: JSONData) -> None:
    """Validate a legacy component backup and supported optional settings."""
    data = component_backup
    component: JSONData = data["component"]
    validate_schema(
        data,
        "weblate-component.schema.json",
    )
    component["repoweb_translations"] = (
        "https://example.com/translations/{{filename}}#L{{line}}"
    )
    validate_schema(
        data,
        "weblate-component.schema.json",
    )
    component["push_on_update"] = False
    validate_schema(
        data,
        "weblate-component.schema.json",
    )
    for vcs_params in (
        {},
        {"git_force_push": True},
        {
            "custom_string": "value",
            "custom_integer": 42,
            "custom_boolean": False,
            "merge_request_merge_method": "custom-method",
        },
    ):
        component["vcs_params"] = vcs_params
        validate_schema(data, "weblate-component.schema.json")
    for invalid_vcs_params in (
        {"custom": None},
        {"custom": 1.5},
        {"custom": []},
        {"custom": {}},
        None,
        "invalid",
        1,
        False,
        [],
    ):
        invalid_data = copy.deepcopy(data)
        invalid_data["component"]["vcs_params"] = invalid_vcs_params
        with pytest.raises(ValidationError):
            validate_schema(invalid_data, "weblate-component.schema.json")
    component.update(
        {
            "secondary_language": None,
            "inherit_license": True,
            "inherit_agreement": True,
            "inherit_new_lang": True,
            "inherit_language_code_style": True,
            "inherit_secondary_language": True,
            "inherit_enforced_checks": True,
            "inherit_commit_message": True,
            "inherit_add_message": True,
            "inherit_delete_message": True,
            "inherit_merge_message": True,
            "inherit_addon_message": True,
            "inherit_pull_message": True,
        }
    )
    validate_schema(
        data,
        "weblate-component.schema.json",
    )
    invalid_inheritance = copy.deepcopy(data)
    invalid_inheritance["component"]["inherit_enforced_checks"] = "yes"
    with pytest.raises(ValidationError):
        validate_schema(
            invalid_inheritance,
            "weblate-component.schema.json",
        )
    invalid_file_format_params = copy.deepcopy(data)
    invalid_file_format_params["component"]["file_format_params"] = {
        "po_line_wrap": None
    }
    with pytest.raises(ValidationError):
        validate_schema(
            invalid_file_format_params,
            "weblate-component.schema.json",
        )
    invalid_key_filter = copy.deepcopy(data)
    invalid_key_filter["component"]["key_filter"] = False
    with pytest.raises(ValidationError):
        validate_schema(
            invalid_key_filter,
            "weblate-component.schema.json",
        )
    component["secondary_language"] = "de"
    validate_schema(
        data,
        "weblate-component.schema.json",
    )
    component["category"] = "my-category"
    validate_schema(
        data,
        "weblate-component.schema.json",
    )

    # Weblate 5.13+ backup with separate model for pending changes
    for unit in data["units"]:
        del unit["pending"]
    data["pending_unit_changes"] = [
        {
            "translation_id": 10,
            "unit_id_hash": "1234567890abcdef",
            "author": "weblate",
            "target": "hello world",
            "explanation": "simple explanation",
            "source_unit_explanation": "simple source explanation",
            "timestamp": "2019-11-18T18:58:30.845Z",
            "state": 0,
            "add_unit": False,
        }
    ]
    validate_schema(
        data,
        "weblate-component.schema.json",
    )


@pytest.fixture
def glossary_review_backup(component_backup: JSONData) -> JSONData:
    """Return a component backup with proposals with and without translations."""
    component_backup["component"].update(is_glossary=True, glossary_term_review=True)
    component_backup["glossary_term_proposals"] = [
        {
            "source": "Dock",
            "context": "Hardware",
            "explanation": "Connects a device to peripherals.",
            "target": "Dockingstation",
            "translation_language": "de",
            "another_meaning": True,
            "user": "translator",
            "timestamp": "2026-12-09T09:00:00+00:00",
        },
        {
            "source": "Workspace",
            "context": "",
            "explanation": "",
            "target": "",
            "translation_language": None,
            "another_meaning": False,
            "user": None,
            "timestamp": "2026-12-09T10:00:00Z",
        },
    ]
    return component_backup


@pytest.mark.parametrize("review_enabled", [True, False])
def test_component_backup_accepts_glossary_review(
    glossary_review_backup: JSONData, *, review_enabled: bool
) -> None:
    """Accept populated proposals with either review setting."""
    glossary_review_backup["component"]["glossary_term_review"] = review_enabled
    validate_schema(glossary_review_backup, "weblate-component.schema.json")


@pytest.mark.parametrize("value", [None, 1, "true"])
def test_component_backup_rejects_non_boolean_glossary_review(
    component_backup: JSONData, value: object
) -> None:
    """Reject values other than a JSON boolean for the review setting."""
    component_backup["component"]["glossary_term_review"] = value
    with pytest.raises(ValidationError) as error:
        validate_schema(component_backup, "weblate-component.schema.json")
    assert list(error.value.path) == ["component", "glossary_term_review"]
    assert error.value.validator == "type"


@pytest.mark.parametrize(
    "field",
    [
        "source",
        "context",
        "explanation",
        "target",
        "translation_language",
        "another_meaning",
        "user",
        "timestamp",
    ],
)
def test_glossary_proposal_requires_field(
    glossary_review_backup: JSONData, field: str
) -> None:
    """Reject proposals missing any required field."""
    del glossary_review_backup["glossary_term_proposals"][0][field]
    with pytest.raises(
        ValidationError, match=rf"'{field}' is a required property"
    ) as error:
        validate_schema(glossary_review_backup, "weblate-component.schema.json")
    assert list(error.value.path) == ["glossary_term_proposals", 0]


@pytest.mark.parametrize(
    ("field", "value", "validator"),
    [
        ("source", 42, "type"),
        ("source", "", "minLength"),
        ("context", None, "type"),
        ("explanation", [], "type"),
        ("target", False, "type"),
        ("translation_language", 42, "type"),
        ("another_meaning", "false", "type"),
        ("user", 42, "type"),
        ("timestamp", None, "type"),
        ("timestamp", "2026-12-09", "format"),
    ],
)
def test_glossary_proposal_rejects_invalid_field(
    glossary_review_backup: JSONData, field: str, value: object, validator: str
) -> None:
    """Reject malformed proposal values at the affected field."""
    glossary_review_backup["glossary_term_proposals"][0][field] = value
    with pytest.raises(ValidationError) as error:
        validate_schema(glossary_review_backup, "weblate-component.schema.json")
    assert list(error.value.path) == ["glossary_term_proposals", 0, field]
    assert error.value.validator == validator


@pytest.mark.parametrize("field", ["local_revision", "remote_revision"])
@pytest.mark.parametrize("value", ["", "a" * 40, "B" * 64])
def test_component_revision_schema_accepts_object_ids(field: str, value: str) -> None:
    """Allow empty or complete SHA-1 and SHA-256 component revisions."""
    schema = load_schema("weblate-component.schema.json")["properties"]["component"][
        "properties"
    ][field]
    Draft202012Validator(schema).validate(value)


@pytest.mark.parametrize("field", ["local_revision", "remote_revision"])
@pytest.mark.parametrize("value", ["abcdef", "--output=outside", "a" * 40 + "\n"])
def test_component_revision_schema_rejects_invalid_ids(field: str, value: str) -> None:
    """Reject incomplete IDs, Git options, and trailing newlines."""
    schema = load_schema("weblate-component.schema.json")["properties"]["component"][
        "properties"
    ][field]
    with pytest.raises(ValidationError):
        Draft202012Validator(schema).validate(value)


@pytest.mark.parametrize(
    "value",
    ["", "a" * 40, "a" * 40 + ":2", "a" * 40 + ":2," + "b" * 40 + "," + "c" * 40],
)
def test_translation_revision_schema_accepts_file_hashes(value: str) -> None:
    """Allow file hash combinations generated by Weblate."""
    schema = load_schema("weblate-component.schema.json")["properties"]["translations"][
        "items"
    ]["properties"]["revision"]
    Draft202012Validator(schema).validate(value)


@pytest.mark.parametrize(
    "value",
    [
        "abcdef",
        "--output=outside",
        "a" * 40 + "\n",
        "A" * 40,
        "a" * 40 + "," + "b" * 40 + "," + "c" * 40 + "," + "d" * 40,
        "a" * 40 + "," + "b" * 40 + ":2",
    ],
)
def test_translation_revision_schema_rejects_invalid_hashes(value: str) -> None:
    """Reject malformed translation revision combinations."""
    schema = load_schema("weblate-component.schema.json")["properties"]["translations"][
        "items"
    ]["properties"]["revision"]
    with pytest.raises(ValidationError):
        Draft202012Validator(schema).validate(value)


@pytest.mark.parametrize(
    "path",
    [
        ("units", "items", "properties", "id_hash"),
        ("screenshots", "items", "properties", "units", "items"),
        ("pending_unit_changes", "items", "properties", "unit_id_hash"),
    ],
)
def test_component_checksum_schema_requires_exact_hex(path: tuple[str, ...]) -> None:
    """Require exact unit checksum syntax in every backup reference."""
    schema = load_schema("weblate-component.schema.json")["properties"]
    for part in path:
        schema = schema[part]
    Draft202012Validator(schema).validate("1234567890abcdef")
    for value in ("x1234567890abcdef", "1234567890abcdef\n", "ABCDEF1234567890", 1):
        with pytest.raises(ValidationError):
            Draft202012Validator(schema).validate(value)


merge_body = {
    "change_id": 1,
    "action": "Merged repository",
    "timestamp": "2017-06-15T11:30:47.325000+00:00",
    "url": "https://example.com/projects/test/test/",
    "component": "test",
}

new_string_body = {
    "change_id": 2,
    "action": "New source string",
    "timestamp": "2017-06-15T11:30:47.372000+00:00",
    "url": "https://example.com/translate/test/test/cs/?checksum=6412684aaf018e8e",
    "component": "test",
    "translation": "cs",
    "source": ["Hello, world!\n"],
}

new_translation_body = {
    "change_id": 12,
    "action": "New translation",
    "timestamp": "2019-10-17T15:57:08.772591+00:00",
    "url": "https://example.com/translate/test/test/cs/?checksum=6412684aaf018e8e",
    "target": ["Ahoj svete!\n"],
    "author": "testuser",
    "user": "testuser",
    "project": "test",
    "component": "test",
    "translation": "cs",
    "source": ["Hello, world!\n"],
}

resource_update_body = {
    "change_id": 6,
    "action": "Resource update",
    "timestamp": "2017-06-15T11:30:47.410000+00:00",
    "url": "https://example.com/projects/test/test/cs/",
    "project": "test",
    "component": "test",
    "translation": "cs",
}

removal_body = {
    "change_id": 9,
    "action": "Removed project",
    "timestamp": "2019-10-17T15:57:08.559420+00:00",
    "target": "test",
    "user": "testuser",
}

new_contributor_body = {
    "change_id": 11,
    "action": "New contributor",
    "timestamp": "2019-10-17T15:57:08.759960+00:00",
    "url": "https://example.com/translate/test/test/cs/?checksum=6412684aaf018e8e",
    "author": "testuser",
    "user": "testuser",
    "project": "test",
    "component": "test",
    "translation": "cs",
    "source": ["Hello, world!\n"],
}

invalid_body = {
    "change_id": 1,
    "action": "Merged repository",
    "timestamp": "invalid datetime",
    "url": "https://example.com/projects/test/test/",
    "component": "test",
}

body_with_context = {
    "change_id": 10,
    "action": "Contributor joined",
    "timestamp": "2025-07-15T09:30:14.898792+00:00",
    "url": "http://example.com/translate/test/test/cs/?checksum=6412684aaf018e8e",
    "author": "testuser",
    "user": "testuser",
    "project": "test",
    "component": "test",
    "translation": "cs",
    "source": ["Hello, world!\n"],
    "context": "test-context",
}


def test_weblate_messaging_merge() -> None:
    """Test Weblate Messaging schema to validate a repository merge event."""
    validate_schema(merge_body, "weblate-messaging.schema.json")


def test_weblate_messaging_new_string() -> None:
    """Test Weblate Messaging schema to validate a new source string event."""
    validate_schema(new_string_body, "weblate-messaging.schema.json")


def test_weblate_messaging_resource_update() -> None:
    """Test Weblate Messaging schema to validate a resource update event."""
    validate_schema(resource_update_body, "weblate-messaging.schema.json")


def test_weblate_messaging_removal() -> None:
    """Test Weblate Messaging schema to validate a project removal event."""
    validate_schema(removal_body, "weblate-messaging.schema.json")


def test_weblate_messaging_new_contributor() -> None:
    """Test Weblate Messaging schema to validate a new contributor event."""
    validate_schema(new_contributor_body, "weblate-messaging.schema.json")


def test_weblate_messaging_new_translation() -> None:
    """Test Weblate Messaging schema to validate a new translation event."""
    validate_schema(new_translation_body, "weblate-messaging.schema.json")


def test_weblate_messaging_with_category() -> None:
    """Test Weblate Messaging schema to validate body with category field."""
    body = copy.deepcopy(new_string_body)
    body["category"] = ["category-1", "subcategory-1"]
    validate_schema(body, "weblate-messaging.schema.json")


def test_weblate_invalid_body() -> None:
    """Test Weblate Messaging schema to validate an invalid body."""
    is_invalid = False
    try:
        validate_schema(invalid_body, "weblate-messaging.schema.json")
    except ValidationError:
        is_invalid = True

    assert is_invalid


def test_weblate_body_with_context() -> None:
    """Test Weblate Messaging schema to validate body with a context field."""
    validate_schema(body_with_context, "weblate-messaging.schema.json")


def test_component_backup_comment_classification(component_backup: JSONData) -> None:
    """Allow new classification names without changing the backup schema."""
    comment = component_backup["units"][0]["comments"][0]
    for value in ("general", "source_issue", "future_kind"):
        comment["classification"] = value
        validate_schema(component_backup, "weblate-component.schema.json")
    for invalid in (True, "", "x" * 33):
        comment["classification"] = invalid
        with pytest.raises(ValidationError):
            validate_schema(component_backup, "weblate-component.schema.json")

Changelog
=========

2026.16
-------

* Added an optional ``classification`` field to comments in component backups to distinguish source issues from general comments.

2026.15
-------

* Added support for the glossary term review setting and pending source-term proposals in component backups.
* Schema validation now rejects user data exports and project backups containing more than 50 saved searches.

2026.14
-------

* Added branch discovery settings to project backups.

2026.13
-------

* Migrated all schemas to JSON Schema Draft 2020-12, using ``$defs`` for reusable definitions and removing legacy nested fragment identifiers. External validators must support the new draft; exported JSON formats are unchanged.
* Fixed validation of every nested category in project backups, including rejecting non-object children.
* Validated project backup revisions and unit checksums more strictly.
* Relaxed VCS parameter validation in component backups to allow additional parameters.
* Added a manifest schema for the JavaScript and translation files CDN add-ons.
* Verified Kotlin SDK schemas against Weblate and expanded build and manifest validation coverage.

2026.12
-------

* Added saved searches to project backups and user-data exports.

2026.11
-------

* Expanded user-data exports for portable account settings, public profiles, and all notification settings using portable project and component paths.
* Added support for Python 3.15.

2026.10
-------

* Added the push on update setting to component backups.
* Added built-in team tracking to project backups.

2026.9
------

* Added schemas for Kotlin SDK build registration and CDN manifests.
* Added the translation repository browser field to component backups.

2026.8
------

* Added the public sharing setting to project backups.
* Added type annotations to the messaging API.

2026.7
------

* Added the visible listing columns preference to the user data schema.
* Added VCS parameters to component backups.
* Added support for inherited enforced checks in backups.
* Extended backup schemas to cover missing project and component settings.

2026.6
------

* Added the wide tables preference to the user data schema.

2026.5
------

* Added optional workspace translation-memory flags to project backups.

2026.4
------

* Fixed version in the published package.

2026.3
------

* Added support for inherited settings in project backups.

2026.2
------

* Added support for team membership language filters in backups.

2026.1
------

* The set_language_team field in the project backup schema made optional.
* Code cleanups.

2025.6
------

* Cleaned up dependencies.

2025.5
------

* Extended the memory to include a "status" field.
* Extended the memory to include a "context" field.
* Added `context` field in the messaging schema.

2025.4
------

* Added support for new pending units tracking in backups.

2025.2
------

* Extended the messaging schema to include "category" field, as a list of category and subcategory slugs.

2025.1
------

* Released on 16th April 2025.
* Extended backup schema to cover teams and categories.

2024.2
------

* Released on 6th November 2024.
* Added schema for Weblate Fedora Messaging.
* Added support for Python 3.13.
* Clarified language field in the component backup schema.

2024.1
------

* Released on 9th April 2024.
* Dropped support for Python 3.7 and 3.8.
* Added support for Python 3.12.
* Clarified address field on user data.

2023.3
------

* Released on 8th June 2023.
* Added theme to user data.

2023.2
------

* Released on 2nd March 2023.
* Fixed project backup with unicode website URLs.

2023.1
------

* Released on 5th February 2023.
* Fixed testsuite failure.
* Added support for Python 3.11 and 3.10.
* Dropped support for Python 3.6.
* Fixed project backups schema to allow blank project website.

2022.1
------

* Released on 17th August 2022.
* Added validate_schema API.
* Added caching to schema loading.
* Added timestamp validation.
* Switched to CalVer versioning.
* Added schema for component backups.

0.8
---

* Released on 25th July 2022.
* Added schema for project backups.

0.7
---

* Released on 17th Match 2021.
* Fixed minor syntax issue in user data schema.

0.6
---

* Released on 5th Match 2021.
* Improved examples.
* Fixed license information.

0.5
---

* Released on 8th Decemeber 2020.
* Fixed validation of translation memory entries with newlines.

0.4
---

* Released on 5th August 2020.
* Added schema for user downloadable data.

0.3
---

* Released on 10th March 2020.
* Switch to more standard naming of schema files (.schema.json).

0.2
---

* Released on 10th March 2020.
* Fixed language code validation.

0.1
---

* Released on 10th March 2020.
* Initial release.

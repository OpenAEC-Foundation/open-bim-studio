# SPDX-License-Identifier: MPL-2.0
"""Example extension: tags every column, and counts the columns.

The application starts this with the command's id as the last argument
(`tag-all` or `count`, see manifest.json).
"""
import sys

from obs_extension import App

COLUMN_ROLE = 0
# Where a tag stands from its column's axis, in metres.
TAG_OFFSET = (0.45, 0.45)


def columns_of(app):
    return [member for member in app.elements()["linears"] if member["role"] == COLUMN_ROLE]


def tag_all(app):
    columns = columns_of(app)
    tagged_already = {tag["element"] for tag in app.tags()}
    untagged = [column for column in columns if column["id"] not in tagged_already]
    with app.group("Tag columns"):
        for column in untagged:
            x, y = column["start"][0], column["start"][1]
            app.tag(column["id"], x + TAG_OFFSET[0], y + TAG_OFFSET[1])
    skipped = len(columns) - len(untagged)
    note = f"Tagged {len(untagged)} of {len(columns)} columns"
    if skipped:
        note += f" ({skipped} had a tag already)"
    app.message(note)


def count(app):
    app.message(f"{len(columns_of(app))} columns in the model")


def main():
    command = sys.argv[-1]
    app = App()
    if command == "tag-all":
        tag_all(app)
    elif command == "count":
        count(app)
    else:
        sys.exit(f"unknown command {command}")


if __name__ == "__main__":
    main()

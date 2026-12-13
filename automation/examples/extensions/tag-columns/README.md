# Tag columns: an example extension

Adds a tab **Extensions** with two buttons: **Tag columns** tags every column that has no tag
yet (one undo step) and says how many on the status line; **Count columns** only counts.

Install it by copying this folder into your extensions folder
(`~/.config/open-bim-studio/extensions/` on Linux, `%APPDATA%\Open BIM Studio\extensions\` on
Windows), then **Collaborate > Automation > Extensions > Reload** and **Enable**. It needs
Python 3 on the PATH.

`obs_extension.py` is the client of the automation API; copy it into an extension of your own.
How extensions work: [`docs/wiki/Extensions.md`](../../../../docs/wiki/Extensions.md).

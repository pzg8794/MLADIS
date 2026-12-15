# Calendar Evidence - 2026-12-15

See [the feature QA record](../../ops.calendar.workspace.md) for exact environment
and acceptance boundaries. Captures were made in the Codex browser on December
15, 2026, approximately 22:49-23:05 UTC. Before: actual canonical
`http://127.0.0.1:8000/ops/calendar/`, cropped to exclude the owner header. After:
actual isolated Django `/ops/calendar/?date=2038-01-11&view=week` and existing
reservation routes, synthetic January 2038 data and synthetic staff/guests only.
No screenshot is production evidence. The containing commit pins the source and
these images; served JS/CSS hashes are recorded in the QA page.

| Image | SHA-256 |
| --- | --- |
| calendar-1440.jpg | `05799c3fa94c75df0d6e69084f992a5d103c7a246fa8a1b995381615d375d8df` |
| calendar-834.jpg | `90e7f0a64f7c6905a1423609e81e9b524da1ae0aeb844db020fde7d8c6515b81` |
| calendar-390.jpg | `3ddd89cb414e8e29581b038680f92bfde856d75cc195b37fbed7bfe2187bec71` |
| calendar-before-390.jpg | `1663a64be2a4b24c5f724589d337979fc70a9fcab236b3d5933c3014010fff51` |
| calendar-created-inquiry-390.jpg | `6954b991a7e20eeaee71e9ff96c95433bae36deb405180508b9cd89a0e74bdda` |
| calendar-handoff-390.jpg | `667abadf3514a21a8117429e3d0197c4f6046cd4966133a2d6c8f694bcd8a452` |
| calendar-reservation-prefill-390.jpg | `7a94dfc5fa3544d8a07772a3476b7b83eca56a124d1bbb4ef96d4d1480d9c86f` |
| calendar-rooms-390.jpg | `2d3e2daf0c1675e8a564694ec26834829014bf248a6333ec101b2dac3bb870d4` |

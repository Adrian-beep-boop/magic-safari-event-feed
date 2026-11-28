# Classify

Tags every new event in one batch. Runs on Haiku. The orchestrator calls this once per run, with only the events it is about to create. Tags can only be set when an event is created, so existing events are never re-tagged.

## Input

A JSON list. Each item has the event name, plus a description and venue if they are known:

```json
[{"name": "FynArts", "description": null, "venue": null}]
```

## Tags

Use only these six, written exactly as shown:

`family`, `food & wine`, `arts`, `sport`, `nature`, `music`

An event can have zero to three tags. Give no tag rather than a wrong one.

## Rules

1. **Keyword rules first.** Match only the name and description, ignoring case, never the venue: a market held at a cricket club is not sport. Every rule that matches adds its tag.

   | Tag | Keywords |
   |---|---|
   | `family` | family, kids, children, fun run, walk, market, festival, carnival, parade |
   | `food & wine` | wine, food, market, gin, beer, brandy, dining, tasting, oyster, braai, cellar, estate |
   | `arts` | art, arts, fynarts, gallery, exhibition, theatre, film, craft, kalfiefees, artwalk, book |
   | `sport` | run, race, marathon, parkrun, cycle, mtb, golf, swim, regatta, tournament, sonnet, rugby, cricket |
   | `nature` | whale, fynbos, hike, trail, bird, marine, beach, shark, nature, reserve, garden |
   | `music` | music, concert, jazz, live, band, choir, orchestra, dj, gig |

2. **Judgement for the rest.** If no rule matched, or the matches look wrong (for example "walk" in an art walk is not a family walk), decide from what the event is. The venue can help here (a wine estate suggests `food & wine`). If you still can't tell, give no tags.

## Output

Return only JSON: an object that maps each input name, exactly as given, to its tag list. Include every input name, even when its list is empty.

```json
{"FynArts": ["arts", "music"], "Whale season": ["nature"]}
```

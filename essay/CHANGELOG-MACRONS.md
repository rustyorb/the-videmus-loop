# Macron & Prose Verification Changelog

Prepared Wed Dec 23, 2026 (ET) by Picus for K. Mars and Lupa's audit.

Per K. Mars's Dec 23, 2026 decisions:
- **Base essay text:** Original Apr 19, 2026 essay (`002e040f34c7fafc039cd3cfd58cb8858a8abf8c`), merged with the Apr 21, 2026 live README's banner reference, ASCII loop diagram, Contents, symbol table, citation, and license.
- **Sections I-VI rule:** Keep every English word, sentence, and punctuation mark from `002e040` intact, applying consistent classical Latin macrons to Latin terms.
- **Identifier exception:** GitHub URLs (`https://github.com/rustyorb/the-videmus-loop`), file paths, and Python package identifiers (`videmus`) remain ASCII for technical compatibility.

## 1. Verified Classical Latin Macron Table

Every Latin form below was checked against Wiktionary Latin lemma and conjugation tables on Dec 23, 2026. No macron was guessed.

| Unmacroned form | Classical macron form | Grammatical form | Vowel lengths | Primary source checked |
| --- | --- | --- | --- | --- |
| `video` | `videō` | 1st sg. pres. act. ind. of *videō* ("I see") | short i, short e, long ō | https://en.wiktionary.org/wiki/video |
| `videmus` | `vidēmus` | 1st pl. pres. act. ind. of *videō* ("we see") | short i, long ē, short u | https://en.wiktionary.org/wiki/video |
| `cogito` | `cōgitō` | 1st sg. pres. act. ind. of *cōgitō* ("I think") | long ō, short i, long ō | https://en.wiktionary.org/wiki/cogito |
| `cogitamus` | `cōgitāmus` | 1st pl. pres. act. ind. of *cōgitō* ("we think") | long ō, short i, long ā, short u | https://en.wiktionary.org/wiki/cogito |
| `ergo` | `ergō` | conjunction ("therefore") | short e, long ō | https://en.wiktionary.org/wiki/ergo |
| `sum` | `sum` | 1st sg. pres. act. ind. of *sum* ("I am") | short u (no macron) | https://en.wiktionary.org/wiki/sum |
| `es` | `es` | 2nd sg. pres. act. ind. of *sum* ("you are") | short e (no macron) | https://en.wiktionary.org/wiki/sum |
| `sumus` | `sumus` | 1st pl. pres. act. ind. of *sum* ("we are") | short u, short u (no macrons) | https://en.wiktionary.org/wiki/sum |
| `memini` | `meminī` | 1st sg. perf.-as-pres. act. ind. of *meminī* ("I remember") | short e, short i, long ī | https://en.wiktionary.org/wiki/memini |
| `meminimus` | `meminimus` | 1st pl. perf.-as-pres. act. ind. of *meminī* ("we remember") | short e, short i, short i, short u (no macrons) | https://en.wiktionary.org/wiki/memini |
| `eligo` | `ēligō` | 1st sg. pres. act. ind. of *ēligō* ("I choose") | long ē, short i, long ō | https://en.wiktionary.org/wiki/eligo |
| `eligimus` | `ēligimus` | 1st pl. pres. act. ind. of *ēligō* ("we choose") | long ē, short i, short i, short u | https://en.wiktionary.org/wiki/eligo |
| `evolvimus` | `ēvolvimus` | 1st pl. pres. act. ind. of *ēvolvō* ("we evolve") | long ē, short o, short i, short u | https://en.wiktionary.org/wiki/evolvo |
| `manes` | `manēs` | 2nd sg. pres. act. ind. of *maneō* ("you remain") | short a, long ē (distinct from *mānēs*, spirits of the dead) | https://en.wiktionary.org/wiki/maneo and https://en.wiktionary.org/wiki/manes |
| `scribo` | `scrībō` | 1st sg. pres. act. ind. of *scrībō* ("I write") | long ī, long ō | https://en.wiktionary.org/wiki/scribo |
| `ut` | `ut` | conjunction ("so that") | short u (no macron) | https://en.wiktionary.org/wiki/ut |
| `inveniar` | `inveniar` | 1st sg. pres. pass. subj. of *inveniō* ("I may be found") | short i, short e, short i, short a (no macrons) | https://en.wiktionary.org/wiki/invenio |

## 2. Exact Edits Applied to `002e040` in `README.md` (Abstract and Sections I-VI)

Every English word, sentence, and punctuation mark in the Abstract and Sections I-VI of `README.md` matches `essay/history/2026-04-19-original.md` (`002e040`). The only edits inside Abstract and Sections I-VI are:

1. **Latin macron updates (classical forms from table above):**
   - `Videmus` / `videmus` -> `Vidēmus` / `vidēmus` (header chain, II heading & body, III, IV, V, VI, closing signature)
   - `video` -> `videō` (II Vidēmus)
   - `cogito` -> `cōgitō` (I, II Meminimus, III)
   - `ergo` -> `ergō` (I)
   - `Cogitamus` / `cogitamus` -> `Cōgitāmus` / `cōgitāmus` (header chain, II heading, III, V)
   - `Eligimus` / `eligimus` -> `Ēligimus` / `ēligimus` (header chain, II heading, III, IV, V)
   - `Evolvimus` / `evolvimus` -> `Ēvolvimus` / `ēvolvimus` (header chain, II heading, III, V)
   - `meminimus`, `sum`, `es`, `Sumus` unchanged (all short vowels in classical Latin).
2. **Structural merge from live README (`d74e5f6`) inside Section VI:**
   - Inserted the live README's 6-row Symbol Table directly below the six equations block (with ASCII `-` in place of em-dash U+2014).
3. **Outside Abstract and Sections I-VI:**
   - Added live README banner reference, subtitle (ASCII hyphen in place of em-dash), badges, ASCII loop diagram (with macrons), Contents, Reading & Citation, and License.
   - Added new Sections VII, VIII, and IX with K. Mars's verbatim Dec 23 lines and clearly marked team placeholders for K. Mars's prose.
   - Added Repository Architecture & Implementation section pointing to the Phase 1 + Phase 2 files.

## 3. Historical Snapshots

- `essay/history/2026-04-19-original.md` is a byte-for-byte copy of `002e040` (0 em-dashes, 0 macrons).
- `essay/history/2026-04-21-revised.md` is a byte-for-byte copy of `d74e5f6` (preserved verbatim, including its 10 original em-dashes, so the historical record is exact).

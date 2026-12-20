# Life Blog translations

The site builds the language selector from the English article and nine local translations. The existing collection includes posts tagged Life and Health. The same build rule applies to Career. For a personal growth or financial reflection, include the Life label alongside the subject label. Do not label a technical article Life just because it mentions money or work.

## New article

1. Write the English article as usual. Use the Life template conventions with paragraphs, headings, list items and separate image blocks. A draft can be previewed in English before its translations are ready.
2. Run `python scripts/prepare_life_languages.py posts/example.html` on the final English source. This prints the title and text units in order, followed by the image descriptions.
3. During drafting, translate the complete piece into Telugu, Hindi, Spanish, Tamil, Kannada, Malayalam, French, German and Simplified Chinese. Keep the author's voice, names, dates, amounts, quotations and qualifications. Translate meaningful image descriptions. Preserve each paragraph boundary, paired * markers for bold text and spaced slash markers for line breaks. Check wording against the English. Text inside pictures is unchanged.
4. Save nine temporary UTF-8 JSON files outside the site, one each for te, hi, es, ta, kn, ml, fr, de and zh. Name each file after its language code, such as te.json. Each file contains its language key with the ordered translated strings and an alt array in image order. Use empty strings for decorative images. A minimal example is `{"es":["El título","Un párrafo."],"alt":[]}`.
5. Run `python scripts/prepare_life_languages.py posts/example.html --translations PATH_TO_FOLDER`. Insert the resulting life_languages field once inside the article's YAML front matter. The ordinary one-article handoff can now carry all translations in the same source file. Never attach temporary translation files.
6. Run the normal site checks, plus `python scripts/test_life_languages.py`. Preview every language on a narrow screen and desktop. Check English restoration and image text alternatives. Follow existing review and release controls.

The build rejects missing packs for non-draft Life articles, changed English text, unbalanced emphasis, missing text, and missing meaningful image descriptions. Use the helper again after edits and review the affected translations. Existing posts keep their packs in this directory by slug. Use only one source of translations per post. These packs are prepared by the author or drafting agent. The website does not send reader content to a translation service.

## Reader behavior

The first visit defaults to English. Selecting a language saves its two-letter code in local storage under jk.life.language.v1 for this site. A URL with a supported language code such as ?lang=te, ?lang=fr or ?lang=en takes precedence for that visit without overwriting a saved choice. With blocked storage, switching works on the current page. With JavaScript disabled, the original English remains readable. The English canonical link, search and feeds stay in place.

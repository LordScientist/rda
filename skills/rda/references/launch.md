# Going live

**Last, and optional.** For the day a finished site meets real visitors, and only then. A page can be beautiful, finished and still not ready: no privacy page, a tracker that starts by itself, a key in the code, "noindex" left over from testing.

## When this starts

| The user says | Do |
|---|---|
| "Let's launch", "make it official", "put it on my domain", "customers will use it", "submit it to the store" | Start this guide |
| "Deploy it", "put it online", "give me a link" | Ask once: "Is this for real visitors, or a preview to look at?" A preview skips all of it |
| A sketch, a class exercise, a demo on this computer, a screen in progress | Nothing. Don't mention policies |

Never earlier than the finish: while the feel, the versions or the movement are still open, this subject only gets in the way. Then ask once, and do what they say:

> Before it goes live, do you want **policies and a launch check**, **only the check**, or **neither**?

- **Both**: everything below.
- **Only the check**: go to part 5, and write `- policies: none. User: "<their words>"` in `.rda/launch.md`. The gate then stops asking for facts and policies. If the site collects anything about people or takes money, say once, in a sentence, that the law where their visitors live may ask for a privacy page. Then respect it.
- **Neither**: nothing. Don't ask again. One exception, because it does harm within hours: if you come across a secret key that visitors can read, always say so.

It also works alone, on a site RDA didn't build. It doesn't need the other gates.

## 1. Collect the facts

A policy is a set of promises. **Never invent one.** Read the code first: forms, database tables, sign-in, payments, statistics, email, uploads, AI services, hosting. Then ask only for what the code can't tell you, in one message, and write it all in `.rda/launch.md`:

```md
- who: Ama Mensah, a sole trader in Accra, hello@example-bakery.com
- visitors: mostly Ghana; delivers nowhere else
- collects: name, phone and address with an order, to deliver it; kept 12 months; in Supabase, payment by Paystack
- sells: bread, paid online; refund within two days if an order is wrong
- children: not aimed at them
- policies: /privacy, /terms, /refunds. User: "I read them, they're right"
- live: https://example-bakery.com. User: "yes, put it online"
```

"Collects" covers more than forms: sign-in, statistics, uploads, messages sent to an AI service, and the visit logs of the host. When the user doesn't know how long something is kept, suggest the shortest time that still does the job, and let them decide.

## 2. Only the pages this site needs

| Page | Needed when | It has to say |
|---|---|---|
| **Privacy** | the site collects anything about a person | who is behind it and how to reach them; what is collected and why; who else receives it, by name, and in which country; how long it is kept; how to see, correct or delete it, and who to complain to; the date |
| **Cookie choice** | something not strictly necessary is saved on the device, or visitors are followed | what each one is for; accept and reject, equally easy; a way to change your mind later |
| **Terms** | people pay, make an account, or post things | what they get, what isn't allowed, what happens when it goes wrong, which country's law |
| **Refunds and delivery** | the site sells | price with every fee, delivery time, how to cancel and get money back |
| **Who we are** | the site sells, or speaks for a business | full name, legal form, address, phone, email |
| **Accessibility** | public bodies, schools, larger companies | what works, what doesn't yet, who to tell |

**Most small sites need no cookie banner.** A portfolio without trackers that saves only a theme choice doesn't. Don't add one "to be safe": it annoys everybody and protects nobody. The better fix is usually to remove what makes it necessary: statistics that save nothing on the device, fonts served from the site itself, a video that loads only when pressed.

When a choice is needed, design it like any other part of the page, in the chosen system: a quiet strip and not a wall, two buttons of the same size and weight, nothing ticked beforehand, and **nothing starts before "accept"**. A beautiful notice in front of a tracker that already runs is worse than none, because it says something untrue.

## 3. Write them like a person

Short sentences, in the site's own voice and language, with real headings. "We keep your order for 12 months, then delete it" and not "data may be retained as necessary". Say only what the code does. If you don't know a fact, leave it in [brackets] and ask: the check refuses to pass while one is left. Never copy another company's policy: it promises things this site doesn't do, and it is their text.

**Show every page to the user and wait for them to read it.** It is their promise, not yours. Say plainly, once: you aren't a lawyer and this is a careful draft. When there is health, money, children, location, or data about many people, tell them to have a lawyer read it before launch, and don't soften that.

## 4. The rules where the visitors live

Rules change, and this page gets old. **Look them up on the regulator's own site on the day**, and tell the user what you found, with links. Where to start (read on 1 January 2027):

- **Ghana.** Data Protection Act, 2012 (Act 843). The Data Protection Commission (dpc.gov.gh) says every data controller and processor must register before processing personal data, and renew every two years. Registering is the user's job: give them the page, never do it for them. Selling online: the Electronic Transactions Act, 2008 (Act 772), section 47, lists what a shop has to show, among them full name and legal status, physical address, phone, email, and the return, exchange and refund policy. New bills for both laws were published in 2025, so check whether they have passed.
- **European Union and United Kingdom.** They can apply to a site elsewhere that offers things to people there. GDPR Article 13 lists what a privacy page says. Cookies that aren't strictly necessary need a yes first, and saying no must be as easy. The UK has small exceptions for some statistics (ico.org.uk).
- **Anywhere else.** Search "<country> data protection authority", and start from the authority, not from a company that sells banners.

If people anywhere may visit but the site is aimed at one country, start with that country and say so.

## 5. Check the site itself

```bash
node scripts/launch.mjs <address> --out .rda        # add --sells for a shop, --private to stay out of search
```

It visits like a stranger who touches nothing, and reports trackers that start by themselves, missing or silent policies, outside services the policy doesn't name, leftover text, broken links, keys in the code, `noindex`, the missing favicon, sharing picture and 404 page. Fix every FAIL and explain every WARN. Answer each CHECK yourself: those are the ones a script can't decide.

**A secret key in the page is an emergency**, not a line in a list. Removing it isn't enough, because it has been public: it must be cancelled and replaced. Only the user can do that. Tell them first, before anything else.

What it can't see, so go through it by hand: a test order or message really arrives; the form refuses nonsense and survives being sent a hundred times; rules on the database stop one user reading another's rows; a backup exists, and somebody has tried to restore it; photos, fonts and icons may be used for business; email you send has a way to stop it; the user knows who gets told when the site is down.

## 6. Open the gate, then look again

```bash
python3 scripts/gate.py launch
```

It opens when the facts are written down, the check has no FAIL, and the user has read the policies and said yes to going live. **Going live is their decision, every time**: an earlier yes to a preview doesn't count.

Once it is online, run `launch.mjs` on the real address. Hosts add their own cookies and headers, and a preview setting often comes along. Then put a date in the user's hands: policies need another look when the site starts collecting something new, and once a year.

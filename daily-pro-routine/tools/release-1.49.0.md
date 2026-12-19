# Repline 1.49.0 release notes

After the Windows installer is published, release.json is updated, the site is deployed and the download version is verified, use the following copy. Deploy the ask and ai functions with the updated FAQ and knowledge. Mark the CLAUDE.md status as live only after release.

## Discord

Post in #announcements (1570387421269467186) with news/winter-themes.jpg attached as files[0]. Allow only the Updates role mention.

<@&1570387326834581535> **Repline 1.49.0 · Pick your winter look**

Open **Profile → Appearance** on the web or Windows. Choose **Smoked Glass** to see the northern lights through your cards, or **Obsidian Gold** for darker panels with warm highlights. Each browser and app remembers your choice.

https://repline.pages.dev/

## News

Verify the image URL first, then insert once.

```sql
insert into public.news_posts (version, title, body, points, image)
select '1.49.0', 'Pick your winter look',
  'Open Profile → Appearance to switch between two winter themes on the web and Windows. Guests can find Appearance under Sign in.',
  array['Smoked Glass lets the northern lights show through your cards.', 'Obsidian Gold pairs darker cards with warm highlights.', 'Your choice stays in this browser or Windows app.'],
  'https://repline.pages.dev/news/winter-themes.jpg'
where not exists (select 1 from public.news_posts where version = '1.49.0');
```

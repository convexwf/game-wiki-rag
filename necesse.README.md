# necesse

确认站点是否启用了 API：

https://necessewiki.com/Special:Version

这个页面通常会显示：

- MediaWiki 版本号
- API 入口 URL
- 已启用的扩展

可以看到以下页面

```markdown
# Entry point URLs

| Entry point  | URL                  |
| ------------ | -------------------- |
| Article path | /$1                  |
| Script path  | /mediawiki           |
| index.php    | /mediawiki/index.php |
| api.php      | /mediawiki/api.php   |
| rest.php     | /mediawiki/rest.php  |
```

所以 API 入口 URL 是：

`https://necessewiki.com/mediawiki/api.php`
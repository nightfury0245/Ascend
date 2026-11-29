async (page) => {
  await page.goto('http://127.0.0.1:18083/preview/');
  await page.getByRole('dialog', {name:'Rewrite one truthful CV bullet'}).waitFor();
  const cue = page.getByRole('button',{name:'I finish breakfast',exact:true});
  await cue.waitFor();
  await cue.click();
  await page.getByRole('button',{name:'Save start plan',exact:true}).click();
  await page.getByText('Saved start plan',{exact:true}).waitFor();
  await page.reload();
  await page.getByRole('button',{name:/Rewrite one truthful CV bullet/}).click();
  await page.getByText('Plan my next start · optional').click();
  await page.getByText('Saved start plan',{exact:true}).waitFor();
  await page.getByRole('button',{name:'Remove plan',exact:true}).click();
  await page.getByText('Saved start plan',{exact:true}).waitFor({state:'hidden'});
  await page.setViewportSize({width:1024,height:980});
  await page.screenshot({path:'output/comparison/2026-11-14/version-b.png',fullPage:true});
  return {version:'B',backend:'real isolated OLE database',save_reload_remove:true,title:await page.title()};
}

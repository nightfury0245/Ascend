async (page) => {
  await page.goto('http://localhost:18082/preview/');
  await page.getByRole('dialog', {name:'Rewrite one truthful CV bullet'}).waitFor();
  if(await page.getByText('Plan my next start · optional').count()) throw Error('Baseline contains new UI');
  if(!await page.getByRole('button',{name:'Start quest',exact:true}).isVisible()) throw Error('Baseline start missing');
  await page.setViewportSize({width:1024,height:980});
  await page.screenshot({path:'output/comparison/2026-11-14/version-a.png',fullPage:true});
  return {version:'A',backend:'real isolated OLE database',new_start_plan_absent:true,title:await page.title()};
}

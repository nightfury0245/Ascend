s=open('shell.html').read()
s=s.replace('/*CSS*/',open('style.css').read()).replace('/*DATA*/',open('data.js').read()).replace('/*APP*/',open('app.js').read())
open('index.html','w').write(s); print(len(s))

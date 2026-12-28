const path=require("path")
const root=path.resolve(__dirname,'..')
const esbuild=require('../client/node_modules/esbuild')
esbuild.buildSync({entryPoints:[path.join(__dirname,'measure.tsx')],bundle:true,minify:true,jsx:"automatic",
  define:{"process.env.NODE_ENV":'"production"'},nodePaths:[path.join(root,'client/node_modules')],
  outfile:path.join(root,'.work/measure.js')})


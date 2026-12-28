const path = require("path")
const root = path.resolve(__dirname,"..")
require("../client/node_modules/esbuild").buildSync({
  entryPoints:[path.join(__dirname,"rounds.tsx")],bundle:true,jsx:"automatic",
  define:{"process.env.NODE_ENV":'"production"'},nodePaths:[path.join(root,"client/node_modules")],
  outfile:path.join(root,".work/print.js")
})

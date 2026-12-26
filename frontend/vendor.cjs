const fs=require('fs')
fs.mkdirSync('public/vendor',{recursive:true})
for(const path of ['leaflet/dist/leaflet.js','leaflet/dist/leaflet.css','plotly.js-basic-dist-min/plotly-basic.min.js']){
 fs.copyFileSync('node_modules/'+path,'public/vendor/'+path.split('/').pop())
}
fs.cpSync('node_modules/leaflet/dist/images','public/vendor/images',{recursive:true})

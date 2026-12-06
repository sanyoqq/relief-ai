export function physicalLegend(scale, count=5){
 const {min,max}=scale;
 if(!Number.isFinite(min)||!Number.isFinite(max)||max<min||!Number.isInteger(count)||count<2||count>100)throw Error('Invalid legend scale');
 return Array.from({length:count},(_,i)=>({gray:Math.round(255*i/(count-1)),mm:min+(max-min)*i/(count-1)}));
}

from pathlib import Path
import subprocess as sp
def build(exe,opts=(),policy='product/policy.c',mapping='catalog/atoms.c'):
 inputs=['base/'+k+'.c' for k in ['TurnLight','TurnLightArb','Cdd_IoHwAb']]
 sp.run(['gcc','-std=c11','-Werror=implicit-function-declaration','-Iinc','-Ibase','-Icatalog','-Iproduct',*opts,*inputs,'catalog/isolated.c','catalog/drivers.c',mapping,policy,'product/main.c','-o',exe],check=True)
if __name__=='__main__':build('results/host',['-O2'])

/* Native Linux launcher; uses only the adjacent bundled Python runtime. */
#define _POSIX_C_SOURCE 200809L
#include <unistd.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int main(int argc, char **argv) {
    char root[4096], python[4096], gui[4096];
    ssize_t n=readlink("/proc/self/exe",root,sizeof(root)-1);
    if(n<1 || n >= (ssize_t)sizeof(root)-1) return 1;
    root[n]='\0';
    char *slash=strrchr(root,'/');
    if(!slash) return 1;
    *slash='\0';
    if(snprintf(python,sizeof(python),"%s/toolchain/bin/python3",root)>=(int)sizeof(python) ||
       snprintf(gui,sizeof(gui),"%s/builder/compile_gui.py",root)>=(int)sizeof(gui)) return 1;
    char **args=calloc((size_t)argc+4,sizeof(char*));
    if(!args) return 1;
    args[0]=python; args[1]="-I"; args[2]=gui;
    for(int i=1;i<argc;i++) args[i+2]=argv[i];
    unsetenv("PYTHONHOME"); unsetenv("PYTHONPATH");
    execv(python,args);
    perror("DK Universal Builder: bundled Python unavailable");
    free(args);
    return 1;
}

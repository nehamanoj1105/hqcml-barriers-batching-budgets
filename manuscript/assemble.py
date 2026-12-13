parts=['p0_front.tex','p1_intro.tex','p2_model.tex','p3_arch.tex','p4_method.tex','p5_results.tex','p6_discussion.tex']
s=''.join(open(p).read()+'\n' for p in parts)
s+='\n\\bibliographystyle{elsarticle-num}\n\\bibliography{revised_references}\n\n\\end{document}\n'
open('revised_manuscript.tex','w').write(s)

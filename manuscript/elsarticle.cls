% LOCAL PREVIEW STUB ONLY - not the real Elsevier class
\NeedsTeXFormat{LaTeX2e}\ProvidesClass{elsarticle}[stub]
\DeclareOption*{}\ProcessOptions\relax
\LoadClass[12pt,a4paper]{article}
\RequirePackage[margin=2.5cm]{geometry}
\newcommand{\journal}[1]{}
\renewcommand{\author}[2][]{\par\noindent{\large #2}\par}
\newcommand{\corref}[1]{$^{*}$}
\newcommand{\ead}[1]{\par\noindent\small Email: #1\par}
\newcommand{\cortext}[2][]{}
\newcommand{\affiliation}[2][]{\par\noindent\small #2\par}
\renewcommand{\title}[1]{\begin{center}{\LARGE\bfseries #1}\end{center}}
\newenvironment{frontmatter}{}{\par\bigskip\hrule\bigskip}
\newenvironment{highlights}{\par\noindent\textbf{Highlights}\begin{itemize}}{\end{itemize}}
\newenvironment{keyword}{\par\noindent\textbf{Keywords:} }{\par}
\newcommand{\sep}{; }
\RequirePackage[numbers,sort&compress]{natbib}

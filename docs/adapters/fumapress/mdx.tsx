// The component vocabulary (docs/PLAN.md, 2.2), mapped onto Fumadocs UI. The only MDX file that knows the engine.
import type { ComponentProps } from "react";
import defaultMdxComponents from "fumadocs-ui/mdx";
import { Pre } from "fumadocs-ui/components/codeblock";
import { Tab, Tabs } from "fumadocs-ui/components/tabs";
import { Step, Steps } from "fumadocs-ui/components/steps";
import { Accordion, Accordions } from "fumadocs-ui/components/accordion";
import { CodeBlock, Wrapped } from "./CodeBlock";
import { Example } from "../../components/Example";
import { Param, Params, Signature } from "../../components/Reference";
import { Card, Cards } from "../../components/Cards";
import { Chip, Chips } from "../../components/Chips";
import { OptionTree } from "../../components/OptionTree";

export default {
  ...defaultMdxComponents,
  pre: ({ children, ...props }: ComponentProps<typeof CodeBlock>) => <CodeBlock {...props}><Pre>{children}</Pre></CodeBlock>,
  // A long list of choices wraps under its parameter instead of scrolling.
  Signature: (props: ComponentProps<typeof Signature>) => <Wrapped value><Signature {...props} /></Wrapped>,
  Tab, Tabs, Step, Steps, Accordion, Accordions,
  Example, Params, Param, Card, Cards, Chips, Chip, OptionTree,
};

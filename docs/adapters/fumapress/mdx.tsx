// The component vocabulary (docs/PLAN.md, 2.2), mapped onto Fumadocs UI. The only MDX file that knows the engine.
import defaultMdxComponents from "fumadocs-ui/mdx";
import { Tab, Tabs } from "fumadocs-ui/components/tabs";
import { Step, Steps } from "fumadocs-ui/components/steps";
import { Accordion, Accordions } from "fumadocs-ui/components/accordion";
import { Example } from "../../components/Example";
import { Param, Params, Signature } from "../../components/Reference";
import { Card, Cards } from "../../components/Cards";
import { Chip, Chips, Doc, Split } from "../../components/Chips";
import { OptionTree } from "../../components/OptionTree";

export default {
  ...defaultMdxComponents,
  Tab, Tabs, Step, Steps, Accordion, Accordions,
  Example, Signature, Params, Param, Card, Cards, Split, Doc, Chips, Chip, OptionTree,
};
